"""BacktestService -- replays historical OHLCV data through a strategy."""

from __future__ import annotations

import json
import logging
import math
import statistics
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.exchange.kraken_client import KrakenClient
from app.models.backtest import BacktestResult
from app.models.bot import Bot

logger = logging.getLogger(__name__)


@dataclass
class _MockPosition:
    """Minimal position stub so strategies can evaluate exit logic during backtests.

    Duck-type compatible with the ``Trade`` model fields that strategies read:
    ``entry_price``, ``opened_at``, ``pair``, ``strategy``.
    """

    entry_price: float
    opened_at: datetime
    pair: str = ""
    strategy: str = ""


class BacktestService:
    """Fetches historical OHLCV data from Kraken and simulates a trading strategy."""

    async def run(
        self,
        db: AsyncSession,
        bot: Bot,
        start_date: object,
        end_date: object,
        interval: int = 60,
        fee_rate: float = 0.0026,
        slippage_rate: float = 0.0005,
        overrides: dict | None = None,
    ) -> BacktestResult:
        """Fetch historical OHLCV and simulate trading strategy.

        Args:
            db: Active async database session.
            bot: Bot ORM row whose parameters drive the simulation.
            start_date: ``datetime.date`` for the start of the backtest window.
            end_date: ``datetime.date`` for the end of the backtest window.
            interval: Candle interval in minutes.
            fee_rate: Proportional transaction fee applied on each leg (default 0.26 %).
            slippage_rate: Proportional slippage applied against the trader (default 0.05 %).
            overrides: Optional dict of strategy param overrides for this run.

        Returns:
            A persisted :class:`BacktestResult` row.
        """
        # Apply strategy param overrides to the bot object for this simulation
        if overrides:
            for key, value in overrides.items():
                if value is not None and hasattr(bot, key):
                    setattr(bot, key, value)

        client = KrakenClient()
        try:
            df = await client.get_ohlc(bot.active_pair, interval=interval)
        finally:
            await client.close()

        # Filter to date range
        start_ts = int(
            datetime.combine(start_date, datetime.min.time())
            .replace(tzinfo=timezone.utc)
            .timestamp()
        )
        end_ts = int(
            datetime.combine(end_date, datetime.min.time())
            .replace(tzinfo=timezone.utc)
            .timestamp()
        )
        df = df[
            (df["timestamp"] >= start_ts) & (df["timestamp"] <= end_ts)
        ].reset_index(drop=True)

        # Simulation state
        equity = bot.initial_equity
        equity_curve = [equity]
        trades: list[float] = []
        in_position = False
        entry_price = 0.0

        bb_period = bot.bb_period
        rsi_period = bot.rsi_period
        start_idx = max(bb_period, rsi_period) + 1

        from app.strategy.mean_reversion import MeanReversionStrategy
        from app.strategy.rsi_reversal import RSIReversalStrategy

        # Instantiate the strategy once -- no need to recreate every candle.
        if bot.strategy == "mean_reversion":
            strat = MeanReversionStrategy(
                bb_period=bb_period,
                bb_std_dev=bot.bb_std,
                rsi_period=rsi_period,
                rsi_threshold=bot.rsi_overbought - 5,
                volume_multiplier=bot.volume_threshold,
                stop_loss_pct=bot.stop_loss_pct,
            )
        else:
            strat = RSIReversalStrategy(
                rsi_period=rsi_period,
                rsi_overbought=bot.rsi_overbought,
                rsi_neutral=50.0,
                stop_loss_pct=bot.stop_loss_pct,
            )

        for i in range(start_idx, len(df)):
            window = df.iloc[: i + 1]
            try:
                # Bug 1 fix: pass a mock position when in_position so the
                # strategy's own exit logic (take-profit, RSI neutral, etc.)
                # is actually evaluated.
                if in_position:
                    mock_pos = _MockPosition(
                        entry_price=entry_price,
                        opened_at=datetime.now(timezone.utc),
                    )
                    signal = await strat.evaluate(window, mock_pos)
                else:
                    signal = await strat.evaluate(window, None)

                close_price = float(df["close"].iloc[i])

                # ---- Entry ------------------------------------------------
                if not in_position and signal.action == "open_short":
                    # Bug 2 fix: account for slippage on entry (selling short).
                    entry_price = close_price * (1 - slippage_rate)
                    in_position = True

                # ---- Strategy-driven exit ---------------------------------
                elif in_position and signal.action == "close_short":
                    exit_price = close_price * (1 + slippage_rate)
                    quantity_notional = equity * bot.max_position_size
                    entry_fee = entry_price * quantity_notional * fee_rate
                    exit_fee = exit_price * quantity_notional * fee_rate
                    pnl = (
                        (entry_price - exit_price) * quantity_notional
                        - entry_fee
                        - exit_fee
                    )
                    equity += pnl
                    trades.append(pnl)
                    in_position = False
                    equity_curve.append(equity)

                # ---- Separate stop-loss check -----------------------------
                if in_position:
                    loss_pct = (close_price - entry_price) / entry_price
                    if loss_pct > bot.stop_loss_pct / 100:
                        exit_price = close_price * (1 + slippage_rate)
                        quantity_notional = equity * bot.max_position_size
                        entry_fee = entry_price * quantity_notional * fee_rate
                        exit_fee = exit_price * quantity_notional * fee_rate
                        pnl = (
                            (entry_price - exit_price) * quantity_notional
                            - entry_fee
                            - exit_fee
                        )
                        equity += pnl
                        trades.append(pnl)
                        in_position = False
                        equity_curve.append(equity)
            except Exception:
                pass  # Skip candles where indicators cannot be computed

        # ------------------------------------------------------------------
        # Aggregate statistics
        # ------------------------------------------------------------------
        wins = [t for t in trades if t > 0]
        win_rate = len(wins) / len(trades) if trades else 0.0
        total_pnl = sum(trades)

        # Max drawdown
        peak = bot.initial_equity
        max_dd = 0.0
        running = bot.initial_equity
        for t in trades:
            running += t
            if running > peak:
                peak = running
            dd = (peak - running) / peak if peak > 0 else 0.0
            if dd > max_dd:
                max_dd = dd

        # Bug 3 fix: Sharpe ratio using percentage returns and crypto
        # annualisation factor (365 days, not 252).
        if len(trades) > 1:
            returns = [t / bot.initial_equity for t in trades]
            mean_ret = statistics.mean(returns)
            std_ret = statistics.stdev(returns)
            sharpe = (mean_ret / std_ret) * math.sqrt(365) if std_ret > 0 else 0.0
        else:
            sharpe = 0.0

        result = BacktestResult(
            bot_id=bot.id,
            started_at=datetime.now(timezone.utc),
            ended_at=datetime.now(timezone.utc),
            pair=bot.active_pair,
            strategy=bot.strategy,
            params=json.dumps({
                "interval": interval,
                "fee_rate": fee_rate,
                "slippage_rate": slippage_rate,
            }),
            total_trades=len(trades),
            win_rate=win_rate,
            total_pnl=total_pnl,
            max_drawdown=max_dd,
            sharpe_ratio=sharpe,
            equity_curve=json.dumps(equity_curve[-100:]),  # keep last 100 points
        )
        db.add(result)
        await db.flush()
        await db.refresh(result)
        return result
