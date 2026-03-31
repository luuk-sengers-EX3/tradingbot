"""Trade ORM model — records every opened and closed position."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.decision import Decision
    from app.models.test_run import TestRun


class Trade(TimestampMixin, Base):
    """Represents an individual trade (short position) tracked by the bot."""

    __tablename__ = "trades"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pair: Mapped[str] = mapped_column()
    strategy: Mapped[str] = mapped_column()
    entry_price: Mapped[float] = mapped_column()
    exit_price: Mapped[float | None] = mapped_column(nullable=True, default=None)
    quantity: Mapped[float] = mapped_column()
    paper: Mapped[bool] = mapped_column(default=True)
    direction: Mapped[str] = mapped_column(default="short")
    opened_at: Mapped[datetime] = mapped_column()
    closed_at: Mapped[datetime | None] = mapped_column(nullable=True, default=None)
    pnl: Mapped[float | None] = mapped_column(nullable=True, default=None)
    status: Mapped[str] = mapped_column(default="open")
    stop_loss_price: Mapped[float | None] = mapped_column(nullable=True, default=None)
    take_profit_price: Mapped[float | None] = mapped_column(nullable=True, default=None)
    bot_id: Mapped[int | None] = mapped_column(
        ForeignKey("bots.id"), nullable=True, default=None
    )
    test_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("test_runs.id"), nullable=True, default=None
    )

    decisions: Mapped[list["Decision"]] = relationship(
        back_populates="trade", lazy="select"
    )
    test_run: Mapped["TestRun | None"] = relationship(back_populates="trades")
