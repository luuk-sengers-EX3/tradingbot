"""VirtualPortfolio — tracks virtual balance, positions, and metrics for paper trading test runs."""

from __future__ import annotations

import json
import logging
import math
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class VirtualPosition:
    """An open virtual position tracked in memory."""

    trade_id: int
    pair: str
    strategy: str
    entry_price: float
    quantity: float
    entry_fee: float
    direction: str = "short"
    opened_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class EquitySnapshot:
    """A point-in-time equity measurement."""

    timestamp: str  # ISO format
    equity: float


class VirtualPortfolio:
    """Manages virtual cash balance, open positions, and performance metrics
    for a single paper-trading test run.

    This is an in-memory tracker that periodically syncs state to the
    TestRun ORM record in the database.
    """

    def __init__(
        self,
        initial_equity: float = 10000.0,
        fee_rate: float = 0.0026,
    ) -> None:
        self._initial_equity = initial_equity
        self._cash = initial_equity
        self._fee_rate = fee_rate
        self._positions: dict[int, VirtualPosition] = {}  # trade_id -> position
        self._equity_curve: list[EquitySnapshot] = [
            EquitySnapshot(
                timestamp=datetime.now(timezone.utc).isoformat(),
                equity=initial_equity,
            )
        ]
        self._peak_equity = initial_equity
        self._max_drawdown = 0.0
        self._closed_pnls: list[float] = []
        self._total_fees = 0.0
        self._winning_trades = 0
        self._total_trades = 0

    # ------------------------------------------------------------------
    # Position management
    # ------------------------------------------------------------------

    def open_position(
        self,
        trade_id: int,
        pair: str,
        strategy: str,
        fill_price: float,
        quantity: float,
        fee: float,
        direction: str = "short",
    ) -> None:
        """Record a new virtual position (long or short).

        For a short sale, we receive cash (minus fee) from the sale,
        but hold an obligation to buy back later.
        For a long buy, we pay cash (plus fee) and hold the asset.
        """
        self._positions[trade_id] = VirtualPosition(
            trade_id=trade_id,
            pair=pair,
            strategy=strategy,
            entry_price=fill_price,
            quantity=quantity,
            entry_fee=fee,
            direction=direction,
            opened_at=datetime.now(timezone.utc),
        )
        if direction == "long":
            # Long buy: we pay the cost plus fee
            cost = fill_price * quantity + fee
            self._cash -= cost
        else:
            # Short sell: we receive proceeds minus fee
            proceeds = fill_price * quantity - fee
            self._cash += proceeds
        self._total_fees += fee

        logger.info(
            "Virtual position opened: trade=%d pair=%s qty=%.6f @ %.2f fee=%.4f cash=%.2f",
            trade_id, pair, quantity, fill_price, fee, self._cash,
        )

    def close_position(
        self,
        trade_id: int,
        fill_price: float,
        fee: float,
    ) -> float | None:
        """Close a virtual position and return the net P&L, or None if position not found.

        For closing a short, we buy back (pay cash + fee).
        For closing a long, we sell (receive cash - fee).
        """
        position = self._positions.pop(trade_id, None)
        if position is None:
            logger.warning("Tried to close unknown position: trade_id=%d", trade_id)
            return None

        if position.direction == "long":
            # Close long: sell to receive proceeds
            proceeds = fill_price * position.quantity - fee
            self._cash += proceeds
            gross_pnl = (fill_price - position.entry_price) * position.quantity
        else:
            # Close short: buy to cover
            cost = fill_price * position.quantity + fee
            self._cash -= cost
            gross_pnl = (position.entry_price - fill_price) * position.quantity

        self._total_fees += fee
        net_pnl = gross_pnl - position.entry_fee - fee

        self._closed_pnls.append(net_pnl)
        self._total_trades += 1
        if net_pnl > 0:
            self._winning_trades += 1

        # Update equity tracking
        self._update_equity()

        logger.info(
            "Virtual position closed: trade=%d pnl=%.4f (gross=%.4f) cash=%.2f equity=%.2f",
            trade_id, net_pnl, gross_pnl, self._cash, self.current_equity,
        )

        return net_pnl

    # ------------------------------------------------------------------
    # Equity tracking
    # ------------------------------------------------------------------

    @property
    def current_equity(self) -> float:
        """Current total equity = cash + unrealized value of open positions.

        For short positions, unrealized P&L = (entry - current) * qty.
        Since we don't have live prices here, we use the entry price
        as a conservative estimate (unrealized = 0 for open positions).
        Cash already reflects the proceeds from opening shorts.
        """
        # Cash already includes short sale proceeds. The obligation is to
        # buy back at market price. Without a live price feed here, equity
        # is approximated as cash (which is accurate when positions are flat).
        return self._cash

    def update_mark_price(self, pair: str, current_price: float) -> None:
        """Update unrealized P&L with a live market price and record equity snapshot.

        Call this periodically (e.g., each candle) to keep equity curve accurate.
        """
        equity = self._cash
        for pos in self._positions.values():
            if pos.pair == pair:
                # For open shorts, unrealized = (entry - current) * qty
                # But cash already has the sale proceeds, so we need to
                # subtract the buyback cost: equity = cash - (current_price * qty)
                # This is handled implicitly: cash includes the sale proceeds,
                # the obligation is current_price * qty
                pass

        # Recalculate total equity properly
        equity = self._calculate_total_equity_with_marks({pair: current_price})
        self._record_equity(equity)

    def _calculate_total_equity_with_marks(
        self, marks: dict[str, float]
    ) -> float:
        """Calculate total equity using mark prices for open positions."""
        equity = self._cash
        for pos in self._positions.values():
            mark = marks.get(pos.pair)
            if mark is not None:
                if pos.direction == "long":
                    # Long: asset value minus estimated sell fee
                    equity += mark * pos.quantity * (1 - self._fee_rate)
                else:
                    # Short: obligation to buy back at mark plus fee
                    buyback_cost = mark * pos.quantity * (1 + self._fee_rate)
                    equity -= buyback_cost
            else:
                if pos.direction == "long":
                    equity += pos.entry_price * pos.quantity * (1 - self._fee_rate)
                else:
                    buyback_cost = pos.entry_price * pos.quantity * (1 + self._fee_rate)
                    equity -= buyback_cost
        return equity

    def _update_equity(self) -> None:
        """Snapshot equity after a trade closes."""
        equity = self.current_equity
        self._record_equity(equity)

    def _record_equity(self, equity: float) -> None:
        """Record an equity snapshot and update peak/drawdown."""
        self._equity_curve.append(
            EquitySnapshot(
                timestamp=datetime.now(timezone.utc).isoformat(),
                equity=equity,
            )
        )

        if equity > self._peak_equity:
            self._peak_equity = equity

        if self._peak_equity > 0:
            drawdown = (self._peak_equity - equity) / self._peak_equity
            if drawdown > self._max_drawdown:
                self._max_drawdown = drawdown

    # ------------------------------------------------------------------
    # Metrics
    # ------------------------------------------------------------------

    @property
    def total_pnl(self) -> float:
        """Sum of all closed trade P&Ls."""
        return sum(self._closed_pnls)

    @property
    def win_rate(self) -> float:
        """Percentage of winning trades."""
        if self._total_trades == 0:
            return 0.0
        return (self._winning_trades / self._total_trades) * 100

    @property
    def sharpe_ratio(self) -> float:
        """Simplified Sharpe ratio (mean / std of returns, annualized)."""
        if len(self._closed_pnls) < 2:
            return 0.0
        mean_ret = statistics.mean(self._closed_pnls)
        std_ret = statistics.stdev(self._closed_pnls)
        if std_ret == 0:
            return 0.0
        return (mean_ret / std_ret) * math.sqrt(252)

    @property
    def max_drawdown(self) -> float:
        """Maximum peak-to-trough drawdown as a decimal (e.g., 0.05 = 5%)."""
        return self._max_drawdown

    def get_metrics(self) -> dict:
        """Return a summary dict of all portfolio metrics."""
        return {
            "initial_equity": self._initial_equity,
            "current_equity": self.current_equity,
            "peak_equity": self._peak_equity,
            "total_pnl": self.total_pnl,
            "total_fees": self._total_fees,
            "total_trades": self._total_trades,
            "winning_trades": self._winning_trades,
            "win_rate": self.win_rate,
            "max_drawdown": self._max_drawdown,
            "sharpe_ratio": self.sharpe_ratio,
            "open_positions": len(self._positions),
        }

    # ------------------------------------------------------------------
    # Serialization (for DB sync)
    # ------------------------------------------------------------------

    def get_equity_curve_json(self) -> str:
        """Return the equity curve as a JSON string for DB storage."""
        # Keep last 500 points to avoid unbounded growth
        points = self._equity_curve[-500:]
        return json.dumps(
            [{"timestamp": s.timestamp, "equity": s.equity} for s in points]
        )

    def get_db_sync_data(self) -> dict:
        """Return a dict of fields to sync back to the TestRun DB record."""
        return {
            "current_equity": self.current_equity,
            "peak_equity": self._peak_equity,
            "total_trades": self._total_trades,
            "winning_trades": self._winning_trades,
            "total_pnl": self.total_pnl,
            "total_fees": self._total_fees,
            "max_drawdown": self._max_drawdown,
            "equity_curve": self.get_equity_curve_json(),
        }
