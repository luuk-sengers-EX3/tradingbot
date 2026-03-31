"""SQLAlchemy ORM models for kraken-short-bot."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""

    pass


class TimestampMixin:
    """Mixin that adds created_at and updated_at columns to a model."""

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )


from app.models.settings import BotSettings  # noqa: E402, F401
from app.models.trade import Trade  # noqa: E402, F401
from app.models.decision import Decision  # noqa: E402, F401
from app.models.bot import Bot  # noqa: E402, F401
from app.models.backtest import BacktestResult  # noqa: E402, F401
from app.models.test_run import TestRun  # noqa: E402, F401
