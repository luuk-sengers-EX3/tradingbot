"""BotSettings ORM model — single-row configuration table."""

from __future__ import annotations

from cryptography.fernet import Fernet
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base, TimestampMixin


class BotSettings(TimestampMixin, Base):
    """Persistent bot configuration stored in the database (single-row, id=1)."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Encrypted API keys (nullable — user may not have configured them yet)
    kraken_api_key: Mapped[str | None] = mapped_column(
        String, nullable=True, default=None
    )
    kraken_api_secret: Mapped[str | None] = mapped_column(
        String, nullable=True, default=None
    )
    anthropic_api_key: Mapped[str | None] = mapped_column(
        String, nullable=True, default=None
    )
    kraken_futures_api_key: Mapped[str | None] = mapped_column(
        String, nullable=True, default=None
    )
    kraken_futures_api_secret: Mapped[str | None] = mapped_column(
        String, nullable=True, default=None
    )

    # Risk parameters
    max_position_pct: Mapped[float] = mapped_column(default=5.0)
    max_open_positions: Mapped[int] = mapped_column(default=3)
    stop_loss_pct: Mapped[float] = mapped_column(default=2.0)
    max_daily_loss_pct: Mapped[float] = mapped_column(default=5.0)
    cooldown_minutes: Mapped[int] = mapped_column(default=30)

    # Strategy parameters
    bb_period: Mapped[int] = mapped_column(default=20)
    bb_std_dev: Mapped[float] = mapped_column(default=2.0)
    rsi_period: Mapped[int] = mapped_column(default=14)
    rsi_overbought: Mapped[int] = mapped_column(default=70)
    rsi_neutral: Mapped[int] = mapped_column(default=50)
    volume_multiplier: Mapped[float] = mapped_column(default=1.5)

    # General settings
    active_pairs: Mapped[str] = mapped_column(default="XBT/USD")
    paper_trading: Mapped[bool] = mapped_column(default=True)
    ai_reasoning_enabled: Mapped[bool] = mapped_column(default=False)
    candle_interval: Mapped[int] = mapped_column(default=5)
    preferred_currency: Mapped[str] = mapped_column(default="USD")
    refresh_rate_ms: Mapped[int] = mapped_column(default=2000)

    @staticmethod
    def encrypt_value(plaintext: str, fernet: Fernet) -> str:
        """Encrypt a plaintext string using the provided Fernet instance."""
        return fernet.encrypt(plaintext.encode()).decode()

    @staticmethod
    def decrypt_value(ciphertext: str, fernet: Fernet) -> str:
        """Decrypt a Fernet-encrypted string."""
        return fernet.decrypt(ciphertext.encode()).decode()

    @staticmethod
    def mask_key(value: str) -> str:
        """Return a masked version of an API key, showing only the last four characters."""
        if not value or len(value) <= 4:
            return "****"
        return "****" + value[-4:]
