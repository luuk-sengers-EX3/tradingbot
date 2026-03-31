"""TestRun ORM model — tracks a paper-trading test session for a bot."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.trade import Trade


class TestRun(TimestampMixin, Base):
    """A paper-trading test session that groups trades and tracks virtual portfolio performance."""

    __tablename__ = "test_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"))
    status: Mapped[str] = mapped_column(default="running")  # running | completed | stopped
    started_at: Mapped[datetime] = mapped_column()
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True, default=None)

    # Virtual portfolio tracking
    initial_equity: Mapped[float] = mapped_column(default=10000.0)
    current_equity: Mapped[float] = mapped_column(default=10000.0)
    peak_equity: Mapped[float] = mapped_column(default=10000.0)

    # Aggregate metrics (updated as trades close)
    total_trades: Mapped[int] = mapped_column(default=0)
    winning_trades: Mapped[int] = mapped_column(default=0)
    total_pnl: Mapped[float] = mapped_column(default=0.0)
    total_fees: Mapped[float] = mapped_column(default=0.0)
    max_drawdown: Mapped[float] = mapped_column(default=0.0)

    # Equity curve snapshots (JSON array of {timestamp, equity} objects)
    equity_curve: Mapped[str] = mapped_column(Text, default="[]")

    # Snapshot of bot config at test start (JSON)
    config_snapshot: Mapped[str] = mapped_column(Text, default="{}")

    # Fee/slippage config used for this run
    fee_rate: Mapped[float] = mapped_column(default=0.0026)  # Kraken taker fee 0.26%
    slippage_rate: Mapped[float] = mapped_column(default=0.0005)  # 0.05% slippage

    # Strategy overrides
    strategy_override: Mapped[str | None] = mapped_column(nullable=True, default=None)
    use_atr_stops: Mapped[bool] = mapped_column(default=True)
    atr_multiplier: Mapped[float] = mapped_column(default=2.0)
    use_trend_filter: Mapped[bool] = mapped_column(default=True)
    use_regime_detection: Mapped[bool] = mapped_column(default=False)
    allow_longs: Mapped[bool] = mapped_column(default=False)
    risk_per_trade: Mapped[float] = mapped_column(default=0.01)

    trades: Mapped[list["Trade"]] = relationship(
        back_populates="test_run", lazy="select"
    )
