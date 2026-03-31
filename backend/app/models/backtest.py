"""BacktestResult ORM model."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base, TimestampMixin


class BacktestResult(TimestampMixin, Base):
    """Stores the outcome of a single backtest run for a bot."""

    __tablename__ = "backtest_results"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    bot_id: Mapped[int] = mapped_column(ForeignKey("bots.id"))
    started_at: Mapped[datetime] = mapped_column()
    ended_at: Mapped[datetime] = mapped_column()
    pair: Mapped[str] = mapped_column()
    strategy: Mapped[str] = mapped_column()
    params: Mapped[str] = mapped_column(Text, default="{}")  # JSON
    total_trades: Mapped[int] = mapped_column(default=0)
    win_rate: Mapped[float] = mapped_column(default=0.0)
    total_pnl: Mapped[float] = mapped_column(default=0.0)
    max_drawdown: Mapped[float] = mapped_column(default=0.0)
    sharpe_ratio: Mapped[float] = mapped_column(default=0.0)
    equity_curve: Mapped[str] = mapped_column(Text, default="[]")  # JSON
