"""Decision ORM model — logs every strategy evaluation and its outcome."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.trade import Trade


class Decision(TimestampMixin, Base):
    """Records a single strategy evaluation, including indicators and reasoning."""

    __tablename__ = "decisions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column()
    strategy: Mapped[str] = mapped_column()
    pair: Mapped[str] = mapped_column()
    action: Mapped[str] = mapped_column()
    confidence: Mapped[float] = mapped_column()
    indicators: Mapped[str] = mapped_column(Text)
    reasoning: Mapped[str] = mapped_column()
    ai_analysis: Mapped[str | None] = mapped_column(nullable=True, default=None)
    trade_id: Mapped[int | None] = mapped_column(
        ForeignKey("trades.id"), nullable=True, default=None
    )
    bot_id: Mapped[int | None] = mapped_column(
        ForeignKey("bots.id"), nullable=True, default=None
    )

    trade: Mapped["Trade | None"] = relationship(back_populates="decisions")
