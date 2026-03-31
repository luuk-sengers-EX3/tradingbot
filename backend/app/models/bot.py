"""Bot ORM model — represents a single trading bot instance with its own config."""

from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base, TimestampMixin


class Bot(TimestampMixin, Base):
    """A single configurable trading bot instance."""

    __tablename__ = "bots"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(default="Default Bot")
    active_pair: Mapped[str] = mapped_column(default="XBT/USD")
    strategy: Mapped[str] = mapped_column(default="mean_reversion")

    # Risk params
    max_position_size: Mapped[float] = mapped_column(default=0.1)
    stop_loss_pct: Mapped[float] = mapped_column(default=2.0)
    take_profit_pct: Mapped[float] = mapped_column(default=3.0)
    max_daily_loss: Mapped[float] = mapped_column(default=5.0)

    # Strategy params
    rsi_period: Mapped[int] = mapped_column(default=14)
    rsi_oversold: Mapped[float] = mapped_column(default=30.0)
    rsi_overbought: Mapped[float] = mapped_column(default=70.0)
    bb_period: Mapped[int] = mapped_column(default=20)
    bb_std: Mapped[float] = mapped_column(default=2.0)
    volume_threshold: Mapped[float] = mapped_column(default=1.5)

    # Trend following params
    fast_ema: Mapped[int] = mapped_column(default=20)
    slow_ema: Mapped[int] = mapped_column(default=50)
    adx_threshold: Mapped[float] = mapped_column(default=25.0)

    # Trading config
    candle_interval: Mapped[int] = mapped_column(default=5)  # minutes
    initial_equity: Mapped[float] = mapped_column(default=10000.0)
    risk_per_trade: Mapped[float] = mapped_column(default=1.0)  # % of equity risked per trade (1.0 = 1%)
    paper_trading: Mapped[bool] = mapped_column(default=True)
    is_active: Mapped[bool] = mapped_column(default=False)

    # Market type: "spot" | "margin" | "futures"
    market_type: Mapped[str] = mapped_column(default="spot")
