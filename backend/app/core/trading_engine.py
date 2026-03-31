"""Core trading engine — orchestrates strategies, risk, and order execution."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.ai.reasoning import AIReasoning
from app.api.websocket import (
    BOT_STATUS,
    DECISION_NEW,
    KILL_SWITCH,
    POSITION_UPDATE,
    manager,
)
from app.config import settings as config_settings
from app.core import decision_service, trade_service
from app.core.paper_executor import PaperExecutor
from app.core.risk_manager import RiskManager
from app.core.virtual_portfolio import VirtualPortfolio
from app.exchange.kraken_client import KrakenClient
from app.exchange.kraken_ws import KrakenWebSocket
from app.models.settings import BotSettings
from app.models.trade import Trade
from app.strategy.base import Signal
from app.strategy.mean_reversion import MeanReversionStrategy
from app.strategy.position_sizer import calculate_position_size
from app.strategy.regime_detector import VolatilityRegimeDetector
from app.strategy.rsi_reversal import RSIReversalStrategy
from app.strategy.grid_trading import GridTradingStrategy
from app.strategy.momentum import MomentumStrategy
from app.strategy.pairs_trading import PairsTradingStrategy
from app.strategy.trend_following import TrendFollowingStrategy

logger = logging.getLogger(__name__)


class TradingEngine:
    """Manages the complete trading lifecycle: data ingestion, strategy evaluation,
    risk checking, order execution, and decision logging."""

    def __init__(self, bot_config: Any = None) -> None:
        self._bot_config = bot_config  # Bot ORM row, if managing a specific bot
        self._running: bool = False
        self._task: asyncio.Task | None = None  # type: ignore[type-arg]
        self._started_at: datetime | None = None
        self._candle_buffers: dict[str, pd.DataFrame] = {}
        self._kill_switch_triggered: bool = False
        self._initial_equity: float = 10000.0

        self._db_factory: async_sessionmaker | None = None
        self._strategies: list[Any] = []
        self._risk_manager: RiskManager | None = None
        self._kraken_client: KrakenClient | None = None
        self._kraken_ws: KrakenWebSocket | None = None
        self._ai_reasoning: AIReasoning | None = None
        self._active_pairs: list[str] = []
        self._paper_trading: bool = True
        self._settings: BotSettings | None = None

        # Paper-trading test run support
        self._test_run_id: int | None = None
        self._paper_executor: PaperExecutor | None = None
        self._virtual_portfolio: VirtualPortfolio | None = None

        # Strategy improvements
        self._regime_detector: VolatilityRegimeDetector | None = None
        self._mr_strategies: list[Any] = []  # Mean-reversion strategies
        self._tf_strategies: list[Any] = []  # Trend-following strategies
        self._allow_longs: bool = False
        self._risk_per_trade: float = 0.01
        self._max_position_size: float = 0.05

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self, db_factory: async_sessionmaker) -> None:
        """Initialise all components and begin the trading loop."""
        self._db_factory = db_factory

        # Load settings from DB
        async with db_factory() as db:
            result = await db.execute(select(BotSettings).where(BotSettings.id == 1))
            self._settings = result.scalar_one_or_none()
            if self._settings is None:
                self._settings = BotSettings(id=1)
                db.add(self._settings)
                await db.commit()
                await db.refresh(self._settings)

        s = self._settings

        if self._bot_config is not None:
            bc = self._bot_config
            # Bot-specific overrides
            self._paper_trading = config_settings.paper_trading or bc.paper_trading
            self._active_pairs = [bc.active_pair]
            self._initial_equity = bc.initial_equity
            self._risk_per_trade = bc.risk_per_trade / 100  # convert % to fraction
            self._max_position_size = (
                bc.max_position_size
            )  # already a fraction (0.1 = 10%)

            strategy_map = {
                "mean_reversion": lambda: [
                    MeanReversionStrategy(
                        bb_period=bc.bb_period,
                        bb_std_dev=bc.bb_std,
                        rsi_period=bc.rsi_period,
                        rsi_threshold=bc.rsi_overbought - 5,
                        volume_multiplier=bc.volume_threshold,
                        stop_loss_pct=bc.stop_loss_pct,
                    )
                ],
                "rsi_reversal": lambda: [
                    RSIReversalStrategy(
                        rsi_period=bc.rsi_period,
                        rsi_overbought=bc.rsi_overbought,
                        rsi_neutral=50,
                        stop_loss_pct=bc.stop_loss_pct,
                    )
                ],
                "trend_following": lambda: [
                    TrendFollowingStrategy(
                        fast_ema=bc.fast_ema,
                        slow_ema=bc.slow_ema,
                        adx_threshold=bc.adx_threshold,
                        stop_loss_pct=bc.stop_loss_pct,
                    )
                ],
                "grid_trading": lambda: [
                    GridTradingStrategy(
                        stop_loss_pct=bc.stop_loss_pct,
                    )
                ],
                "momentum": lambda: [
                    MomentumStrategy(
                        stop_loss_pct=bc.stop_loss_pct,
                    )
                ],
                "pairs_trading": lambda: [
                    PairsTradingStrategy(
                        stop_loss_pct=bc.stop_loss_pct,
                    )
                ],
            }
            factory = strategy_map.get(bc.strategy, strategy_map["mean_reversion"])
            self._strategies = factory()

            self._risk_manager = RiskManager(
                max_position_pct=bc.max_position_size * 100,
                max_open_positions=s.max_open_positions,
                stop_loss_pct=bc.stop_loss_pct,
                max_daily_loss_pct=bc.max_daily_loss,
                cooldown_minutes=s.cooldown_minutes,
            )
        else:
            # Paper trading — env var wins
            self._paper_trading = config_settings.paper_trading or s.paper_trading
            self._initial_equity = 10000.0

            # Active pairs
            self._active_pairs = [
                p.strip() for p in s.active_pairs.split(",") if p.strip()
            ]

            # Strategies
            self._strategies = [
                MeanReversionStrategy(
                    bb_period=s.bb_period,
                    bb_std_dev=s.bb_std_dev,
                    rsi_period=s.rsi_period,
                    rsi_threshold=s.rsi_overbought
                    - 5,  # slightly below overbought for entry
                    volume_multiplier=s.volume_multiplier,
                    stop_loss_pct=s.stop_loss_pct,
                ),
                RSIReversalStrategy(
                    rsi_period=s.rsi_period,
                    rsi_overbought=s.rsi_overbought,
                    rsi_neutral=s.rsi_neutral,
                    stop_loss_pct=s.stop_loss_pct,
                ),
            ]

            # Risk manager
            self._risk_manager = RiskManager(
                max_position_pct=s.max_position_pct,
                max_open_positions=s.max_open_positions,
                stop_loss_pct=s.stop_loss_pct,
                max_daily_loss_pct=s.max_daily_loss_pct,
                cooldown_minutes=s.cooldown_minutes,
            )

        # Kraken clients
        api_key = config_settings.kraken_api_key
        api_secret = config_settings.kraken_api_secret
        self._kraken_client = KrakenClient(api_key=api_key, api_secret=api_secret)

        # WebSocket — use per-bot candle interval if available
        candle_interval = s.candle_interval
        if self._bot_config is not None and hasattr(
            self._bot_config, "candle_interval"
        ):
            candle_interval = self._bot_config.candle_interval
        self._kraken_ws = KrakenWebSocket(
            pairs=self._active_pairs,
            interval=candle_interval,
            on_candle=self._on_candle,
            on_ticker=self._on_ticker,
            rest_client=self._kraken_client,
        )
        await self._kraken_ws.connect()

        # AI reasoning
        self._ai_reasoning = AIReasoning(
            api_key=config_settings.anthropic_api_key,
            enabled=config_settings.ai_reasoning_enabled or s.ai_reasoning_enabled,
        )

        # Paper-trading test run components + strategy overrides
        if self._paper_trading and self._test_run_id is not None:
            fee_rate = 0.0026
            slippage_rate = 0.0005
            async with db_factory() as db:
                from app.models.test_run import TestRun

                result = await db.execute(
                    select(TestRun).where(TestRun.id == self._test_run_id)
                )
                test_run = result.scalar_one_or_none()
                if test_run:
                    fee_rate = test_run.fee_rate
                    slippage_rate = test_run.slippage_rate
                    self._allow_longs = test_run.allow_longs
                    self._risk_per_trade = test_run.risk_per_trade

                    # Apply strategy overrides from test run config
                    self._apply_test_run_config(test_run)

            self._paper_executor = PaperExecutor(
                fee_rate=fee_rate,
                slippage_rate=slippage_rate,
            )
            self._virtual_portfolio = VirtualPortfolio(
                initial_equity=self._initial_equity,
                fee_rate=fee_rate,
            )
            logger.info(
                "Paper executor initialized: fee=%.4f slippage=%.4f",
                fee_rate,
                slippage_rate,
            )

        # Start
        self._running = True
        self._started_at = datetime.now(timezone.utc)
        self._task = asyncio.create_task(self._run_loop())
        self._task.add_done_callback(self._task_done_callback)

        await manager.broadcast(
            {
                "type": BOT_STATUS,
                "data": {"active": True, "paper_trading": self._paper_trading},
            }
        )
        logger.info(
            "Trading engine started. Pairs: %s, Paper: %s",
            self._active_pairs,
            self._paper_trading,
        )

    async def stop(self) -> None:
        """Gracefully stop the trading engine."""
        self._running = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        if self._kraken_ws is not None:
            await self._kraken_ws.disconnect()
        if self._kraken_client is not None:
            await self._kraken_client.close()
            self._kraken_client = None

        # Sync virtual portfolio metrics to TestRun DB record
        await self._sync_test_run()

        self._started_at = None
        await manager.broadcast(
            {
                "type": BOT_STATUS,
                "data": {"active": False},
            }
        )
        logger.info("Trading engine stopped.")

    async def emergency_stop(self, db: AsyncSession) -> int:
        """Close all open positions and halt the engine. Returns positions closed."""
        open_trades = await trade_service.get_open_trades(db)
        count = 0

        for trade in open_trades:
            try:
                if trade.paper or self._paper_trading or config_settings.paper_trading:
                    # Paper trade — just close the DB record
                    latest_close = self._get_latest_close(trade.pair)
                    await trade_service.close_trade(
                        db, trade.id, exit_price=latest_close
                    )
                else:
                    # Live trade — cancel on exchange, then close DB record
                    if self._kraken_client:
                        await self._kraken_client.add_order(
                            pair=trade.pair,
                            direction="buy",
                            order_type="market",
                            volume=str(trade.quantity),
                        )
                    latest_close = self._get_latest_close(trade.pair)
                    await trade_service.close_trade(
                        db, trade.id, exit_price=latest_close
                    )
                count += 1
            except Exception as exc:
                logger.error(
                    "Failed to close trade %d during emergency stop: %s", trade.id, exc
                )

        await self.stop()
        return count

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    async def _run_loop(self) -> None:
        """Main trading evaluation loop."""
        sync_counter = 0
        try:
            while self._running:
                if self._db_factory is None:
                    break

                try:
                    async with self._db_factory() as db:
                        # Determine active strategies (regime-aware)
                        active_strategies = self._get_active_strategies()

                        for pair in self._active_pairs:
                            for strategy in active_strategies:
                                try:
                                    await self._evaluate_pair_strategy(
                                        db, pair, strategy
                                    )
                                except Exception as exc:
                                    logger.error(
                                        "Error evaluating %s/%s: %s",
                                        pair,
                                        strategy.name,
                                        exc,
                                    )

                        # Check kill switch
                        if self._risk_manager:
                            daily_pnl = await trade_service.get_daily_pnl(db)
                            if self._risk_manager.check_kill_switch(
                                daily_pnl, self._initial_equity
                            ):
                                self._kill_switch_triggered = True
                                await manager.broadcast(
                                    {"type": KILL_SWITCH, "data": {}}
                                )
                                logger.critical(
                                    "Kill switch triggered — stopping engine."
                                )
                                self._running = False
                                break

                        await db.commit()
                except Exception as exc:
                    logger.warning("Trading loop DB error (will retry): %s", exc)

                # Sync virtual portfolio to DB every 6th iteration (~30s)
                sync_counter += 1
                if sync_counter >= 6:
                    sync_counter = 0
                    await self._sync_test_run()

                await asyncio.sleep(5)  # Loop interval

        except asyncio.CancelledError:
            return
        except Exception as exc:
            logger.error("Unhandled error in trading loop: %s", exc, exc_info=True)
            self._running = False

    async def _evaluate_pair_strategy(
        self, db: AsyncSession, pair: str, strategy: Any
    ) -> None:
        """Evaluate a single pair/strategy combination and act on the signal."""
        bot_id = self._bot_config.id if self._bot_config else None
        candles = self._candle_buffers.get(pair)
        if candles is None or candles.empty:
            # Don't log every "waiting for data" hold — just debug log it
            logger.debug("No candle data for %s/%s yet.", pair, strategy.name)
            return

        # Get current open position for this pair/strategy
        open_trades = await trade_service.get_open_trades(db)
        current_position: Trade | None = None
        for t in open_trades:
            if t.pair == pair and t.strategy == strategy.name:
                current_position = t
                break

        # Evaluate strategy
        signal: Signal = await strategy.evaluate(candles, current_position)
        signal.pair = pair
        signal.strategy = strategy.name

        if signal.action == "hold":
            # Skip logging routine holds — they're 95%+ of all decisions and just noise.
            # Only debug-log for traceability.
            logger.debug(
                "Hold: %s/%s conf=%.2f %s",
                pair,
                strategy.name,
                signal.confidence,
                signal.reasoning[:80],
            )
            return

        # Risk check
        open_count = len([t for t in open_trades if t.status == "open"])
        risk_decision = await self._risk_manager.check_trade(
            signal, self._initial_equity, open_count
        )

        if not risk_decision.approved:
            await decision_service.create_decision(
                db,
                strategy=signal.strategy,
                pair=signal.pair,
                action="rejected",
                confidence=signal.confidence,
                indicators=signal.indicators,
                reasoning=f"Risk rejected: {risk_decision.reason}",
                bot_id=bot_id,
            )
            return

        # Execute trade
        trade = await self._execute_trade(db, signal, risk_decision, pair)

        # Create decision record
        decision = await decision_service.create_decision(
            db,
            strategy=signal.strategy,
            pair=signal.pair,
            action=signal.action,
            confidence=signal.confidence,
            indicators=signal.indicators,
            reasoning=signal.reasoning,
            trade_id=trade.id if trade else None,
            bot_id=bot_id,
        )

        # Broadcast
        await manager.broadcast(
            {
                "type": POSITION_UPDATE,
                "data": {"pair": pair, "action": signal.action},
            }
        )
        if decision:
            await manager.broadcast(
                {
                    "type": DECISION_NEW,
                    "data": {"id": decision.id, "action": signal.action, "pair": pair},
                }
            )

        # Fire-and-forget AI analysis
        if self._ai_reasoning and decision:
            asyncio.create_task(self._add_ai_analysis(decision.id, signal, candles))

    async def _execute_trade(
        self,
        db: AsyncSession,
        signal: Signal,
        risk_decision: Any,
        pair: str,
    ) -> Trade | None:
        """Execute a trade based on the signal and risk decision."""
        is_paper = config_settings.paper_trading or self._paper_trading
        raw_price = signal.indicators.get("close", 0.0)
        bot_id = self._bot_config.id if self._bot_config else None

        # Dynamic position sizing
        fallback_stop_pct = (
            (self._bot_config.stop_loss_pct / 100) if self._bot_config else 0.02
        )
        stop_dist = (
            abs(raw_price - signal.stop_loss)
            if signal.stop_loss
            else raw_price * fallback_stop_pct
        )
        current_equity = (
            self._virtual_portfolio.current_equity
            if self._virtual_portfolio
            else self._initial_equity
        )
        quantity = signal.position_size or calculate_position_size(
            equity=current_equity,
            risk_per_trade=self._risk_per_trade,
            entry_price=raw_price,
            stop_distance=stop_dist,
            max_position_pct=self._max_position_size,
        )
        if quantity <= 0:
            return None

        try:
            if signal.action in ("open_short", "open_long"):
                is_long = signal.action == "open_long"
                direction = "buy" if is_long else "sell"

                if not is_paper and self._kraken_client:
                    await self._kraken_client.add_order(
                        pair=pair,
                        direction=direction,
                        order_type="market",
                        volume=str(quantity),
                    )

                entry_price = raw_price
                if is_paper and self._paper_executor:
                    fill = self._paper_executor.simulate_fill(
                        raw_price, quantity, direction=direction
                    )
                    entry_price = fill.fill_price

                tp_price = signal.take_profit
                if (
                    tp_price is None
                    and self._bot_config
                    and hasattr(self._bot_config, "take_profit_pct")
                ):
                    tp_pct = self._bot_config.take_profit_pct / 100
                    if is_long:
                        tp_price = raw_price * (1 + tp_pct)
                    else:
                        tp_price = raw_price * (1 - tp_pct)

                sl_price = signal.stop_loss
                if sl_price is None:
                    fallback_stop_pct = (
                        (self._bot_config.stop_loss_pct / 100)
                        if self._bot_config
                        else 0.02
                    )
                    if is_long:
                        sl_price = raw_price * (1 - fallback_stop_pct)
                    else:
                        sl_price = raw_price * (1 + fallback_stop_pct)

                trade = await trade_service.create_trade(
                    db,
                    pair=pair,
                    strategy=signal.strategy,
                    entry_price=entry_price,
                    quantity=quantity,
                    paper=is_paper,
                    direction="long" if is_long else "short",
                    bot_id=bot_id,
                    test_run_id=self._test_run_id,
                    stop_loss_price=sl_price,
                    take_profit_price=tp_price,
                )

                if self._virtual_portfolio and is_paper and self._paper_executor:
                    self._virtual_portfolio.open_position(
                        trade_id=trade.id,
                        pair=pair,
                        strategy=signal.strategy,
                        fill_price=fill.fill_price,
                        quantity=quantity,
                        fee=fill.fee,
                        direction="long" if is_long else "short",
                    )

                if self._risk_manager:
                    self._risk_manager.activate_cooldown(pair)
                return trade

            elif signal.action in ("close_short", "close_long"):
                is_long_close = signal.action == "close_long"
                direction = "sell" if is_long_close else "buy"

                open_trades = await trade_service.get_open_trades(db)
                for t in open_trades:
                    if t.pair == pair and t.strategy == signal.strategy:
                        if not is_paper and self._kraken_client:
                            await self._kraken_client.add_order(
                                pair=pair,
                                direction=direction,
                                order_type="market",
                                volume=str(t.quantity),
                            )

                        exit_price = raw_price
                        pnl_override = None
                        if is_paper and self._paper_executor:
                            fill = self._paper_executor.simulate_fill(
                                raw_price, t.quantity, direction=direction
                            )
                            exit_price = fill.fill_price

                        if (
                            self._virtual_portfolio
                            and is_paper
                            and self._paper_executor
                        ):
                            pnl_override = self._virtual_portfolio.close_position(
                                trade_id=t.id,
                                fill_price=fill.fill_price,
                                fee=fill.fee,
                            )

                        closed = await trade_service.close_trade(
                            db,
                            t.id,
                            exit_price=exit_price,
                            pnl_override=pnl_override,
                        )
                        if closed.pnl and self._risk_manager:
                            self._risk_manager.update_daily_pnl(closed.pnl)
                        return closed
        except Exception as exc:
            logger.error("Trade execution failed for %s: %s", pair, exc)

        return None

    async def _add_ai_analysis(
        self, decision_id: int, signal: Signal, candles: pd.DataFrame
    ) -> None:
        """Fire-and-forget: run AI analysis and attach it to the decision."""
        if self._ai_reasoning is None or self._db_factory is None:
            return
        try:
            analysis = await self._ai_reasoning.analyse_signal(signal, candles)
            if analysis:
                async with self._db_factory() as db:
                    await decision_service.update_decision_ai_analysis(
                        db, decision_id, analysis
                    )
                    await db.commit()
        except Exception as exc:
            logger.warning("AI analysis task failed: %s", exc)

    # ------------------------------------------------------------------
    # WebSocket callbacks
    # ------------------------------------------------------------------

    async def _on_candle(self, pair: str, candle: dict) -> None:
        """Handle an incoming candle from the WebSocket."""
        self._update_candle_buffer(pair, candle)

        # Update virtual portfolio mark-to-market
        if self._virtual_portfolio and "close" in candle:
            self._virtual_portfolio.update_mark_price(pair, float(candle["close"]))

    async def _on_ticker(self, pair: str, ticker: dict) -> None:
        """Handle an incoming ticker update (currently unused)."""
        pass

    def _update_candle_buffer(self, pair: str, candle_row: dict) -> None:
        """Append a candle to the buffer for the given pair, keeping at most 500 rows."""
        new_row = pd.DataFrame([candle_row])
        if pair in self._candle_buffers:
            self._candle_buffers[pair] = pd.concat(
                [self._candle_buffers[pair], new_row], ignore_index=True
            ).tail(500)
        else:
            self._candle_buffers[pair] = new_row

    def _get_latest_close(self, pair: str) -> float:
        """Return the latest close price from the candle buffer, or 0.0 if unavailable."""
        buf = self._candle_buffers.get(pair)
        if buf is not None and not buf.empty:
            return float(buf["close"].iloc[-1])
        return 0.0

    # ------------------------------------------------------------------
    # Test run DB sync
    # ------------------------------------------------------------------

    async def _sync_test_run(self) -> None:
        """Persist virtual portfolio metrics to the TestRun DB record."""
        if (
            self._virtual_portfolio is None
            or self._test_run_id is None
            or self._db_factory is None
        ):
            return
        try:
            from app.models.test_run import TestRun

            sync_data = self._virtual_portfolio.get_db_sync_data()
            async with self._db_factory() as db:
                result = await db.execute(
                    select(TestRun).where(TestRun.id == self._test_run_id)
                )
                test_run = result.scalar_one_or_none()
                if test_run:
                    for key, value in sync_data.items():
                        setattr(test_run, key, value)
                    await db.commit()
        except Exception as exc:
            logger.warning("Failed to sync test run metrics: %s", exc)

    # ------------------------------------------------------------------
    # Regime-aware strategy selection
    # ------------------------------------------------------------------

    def _get_active_strategies(self) -> list[Any]:
        """Select strategies based on current market regime."""
        if self._regime_detector is None:
            return self._strategies

        # Use first pair's candle buffer for regime detection
        pair = self._active_pairs[0] if self._active_pairs else None
        if pair is None:
            return self._strategies

        candles = self._candle_buffers.get(pair)
        if candles is None or candles.empty:
            return self._strategies

        regime = self._regime_detector.detect(candles)

        if regime == "mean_reversion" and self._mr_strategies:
            return self._mr_strategies
        elif regime == "trending" and self._tf_strategies:
            return self._tf_strategies
        else:
            # Ambiguous — use mean reversion with reduced sizing
            return self._mr_strategies if self._mr_strategies else self._strategies

    # ------------------------------------------------------------------
    # Test run strategy configuration
    # ------------------------------------------------------------------

    def _apply_test_run_config(self, test_run: Any) -> None:
        """Override strategies and settings from a TestRun's configuration."""
        import json

        config = (
            json.loads(test_run.config_snapshot) if test_run.config_snapshot else {}
        )
        bc = self._bot_config

        # Extract params with test run overrides falling back to bot defaults
        bb_period = config.get("bb_period") or (bc.bb_period if bc else 20)
        bb_std = config.get("bb_std") or (bc.bb_std if bc else 2.0)
        rsi_period = config.get("rsi_period") or (bc.rsi_period if bc else 14)
        rsi_overbought = config.get("rsi_overbought") or (
            bc.rsi_overbought if bc else 70.0
        )
        volume_threshold = config.get("volume_threshold") or (
            bc.volume_threshold if bc else 1.5
        )
        stop_loss_pct = config.get("stop_loss_pct") or (bc.stop_loss_pct if bc else 2.0)
        max_pos = config.get("max_position_size") or (
            bc.max_position_size if bc else 0.1
        )
        self._max_position_size = max_pos

        use_atr = test_run.use_atr_stops
        atr_mult = test_run.atr_multiplier
        use_trend_filter = test_run.use_trend_filter
        use_regime = test_run.use_regime_detection
        allow_longs = test_run.allow_longs

        fast_ema = config.get("fast_ema") or 20
        slow_ema = config.get("slow_ema") or 50
        adx_threshold = config.get("adx_threshold") or 25.0

        strategy_override = test_run.strategy_override

        # Build mean-reversion strategy
        mr_strat = MeanReversionStrategy(
            bb_period=bb_period,
            bb_std_dev=bb_std,
            rsi_period=rsi_period,
            rsi_threshold=rsi_overbought - 5,
            volume_multiplier=volume_threshold,
            stop_loss_pct=stop_loss_pct,
            use_atr_stops=use_atr,
            atr_multiplier=atr_mult,
            trend_filter=use_trend_filter,
        )

        # Build RSI reversal strategy
        rsi_strat = RSIReversalStrategy(
            rsi_period=rsi_period,
            rsi_overbought=rsi_overbought,
            rsi_neutral=50.0,
            stop_loss_pct=stop_loss_pct,
            use_atr_stops=use_atr,
            atr_multiplier=atr_mult,
        )

        # Build trend-following strategy
        tf_strat = TrendFollowingStrategy(
            fast_ema=fast_ema,
            slow_ema=slow_ema,
            adx_threshold=adx_threshold,
            atr_stop_multiplier=atr_mult,
            stop_loss_pct=stop_loss_pct,
            allow_longs=allow_longs,
            allow_shorts=True,
        )

        # Build grid trading strategy
        grid_strat = GridTradingStrategy(
            atr_grid_multiplier=0.5,
            ma_period=50,
            stop_loss_pct=stop_loss_pct,
            allow_longs=allow_longs,
            allow_shorts=True,
        )

        # Build momentum strategy
        mom_strat = MomentumStrategy(
            lookback_period=20,
            signal_threshold=0.02,
            atr_stop_multiplier=atr_mult,
            stop_loss_pct=stop_loss_pct,
            allow_longs=allow_longs,
            allow_shorts=True,
        )

        # Build pairs/stat-arb strategy
        pairs_strat = PairsTradingStrategy(
            lookback_period=60,
            entry_z_score=2.0,
            exit_z_score=0.5,
            atr_stop_multiplier=atr_mult,
            stop_loss_pct=stop_loss_pct,
            allow_longs=allow_longs,
            allow_shorts=True,
        )

        # Select strategies based on override and regime detection
        if use_regime:
            self._regime_detector = VolatilityRegimeDetector()
            self._mr_strategies = [mr_strat, rsi_strat, grid_strat, pairs_strat]
            self._tf_strategies = [tf_strat, mom_strat]
            self._strategies = [mr_strat]
            logger.info("Regime detection enabled: MR strategies + TF strategies.")
        elif strategy_override == "trend_following":
            self._strategies = [tf_strat]
        elif strategy_override == "rsi_reversal":
            self._strategies = [rsi_strat]
        elif strategy_override == "mean_reversion":
            self._strategies = [mr_strat]
        elif strategy_override == "grid_trading":
            self._strategies = [grid_strat]
        elif strategy_override == "momentum":
            self._strategies = [mom_strat]
        elif strategy_override == "pairs_trading":
            self._strategies = [pairs_strat]
        else:
            # Use bot's configured strategy (already set in start())
            pass

        logger.info(
            "Test run config applied: strategy=%s use_atr=%s trend_filter=%s regime=%s longs=%s",
            strategy_override or "bot_default",
            use_atr,
            use_trend_filter,
            use_regime,
            allow_longs,
        )

    # ------------------------------------------------------------------
    # Hot-reload
    # ------------------------------------------------------------------

    def reload_settings(self, new_settings: Any) -> None:
        """Hot-reload risk parameters from updated settings.

        Increasing max_open_positions allows new trades immediately.
        Decreasing it prevents new trades beyond the limit but never
        auto-closes existing positions.
        """
        if self._risk_manager is None:
            logger.warning("Settings reload skipped — risk manager not initialised.")
            return

        self._risk_manager.update_risk_params(
            max_open_positions=getattr(new_settings, "max_open_positions", None),
            max_position_pct=getattr(new_settings, "max_position_pct", None),
            stop_loss_pct=getattr(new_settings, "stop_loss_pct", None),
            max_daily_loss_pct=getattr(new_settings, "max_daily_loss_pct", None),
            cooldown_minutes=getattr(new_settings, "cooldown_minutes", None),
        )
        self._settings = new_settings
        logger.info("Settings hot-reloaded successfully.")

    def _task_done_callback(self, task: asyncio.Task) -> None:  # type: ignore[type-arg]
        """Log unhandled exceptions from the trading loop task."""
        if task.cancelled():
            return
        exc = task.exception()
        if exc:
            logger.error("Trading loop task failed: %s", exc, exc_info=exc)
            self._running = False
