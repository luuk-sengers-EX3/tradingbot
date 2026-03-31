"""Pydantic schemas for the settings endpoints."""

from __future__ import annotations

from pydantic import BaseModel, field_validator


class SettingsResponse(BaseModel):
    """Response schema for GET /api/settings — API keys are always masked."""

    kraken_api_key: str = ""
    kraken_api_secret: str = ""
    anthropic_api_key: str = ""
    kraken_futures_api_key: str = ""
    kraken_futures_api_secret: str = ""
    max_position_pct: float = 5.0
    max_open_positions: int = 3
    stop_loss_pct: float = 2.0
    max_daily_loss_pct: float = 5.0
    cooldown_minutes: int = 30
    bb_period: int = 20
    bb_std_dev: float = 2.0
    rsi_period: int = 14
    rsi_overbought: int = 70
    rsi_neutral: int = 50
    volume_multiplier: float = 1.5
    active_pairs: str = "XBT/USD"
    paper_trading: bool = True
    ai_reasoning_enabled: bool = False
    candle_interval: int = 5
    preferred_currency: str = "USD"
    refresh_rate_ms: int = 2000


class SettingsUpdate(BaseModel):
    """Request schema for PUT /api/settings — all fields are optional."""

    kraken_api_key: str | None = None
    kraken_api_secret: str | None = None
    anthropic_api_key: str | None = None
    kraken_futures_api_key: str | None = None
    kraken_futures_api_secret: str | None = None
    max_position_pct: float | None = None
    max_open_positions: int | None = None
    stop_loss_pct: float | None = None
    max_daily_loss_pct: float | None = None
    cooldown_minutes: int | None = None
    bb_period: int | None = None
    bb_std_dev: float | None = None
    rsi_period: int | None = None
    rsi_overbought: int | None = None
    rsi_neutral: int | None = None
    volume_multiplier: float | None = None
    active_pairs: str | None = None
    paper_trading: bool | None = None
    ai_reasoning_enabled: bool | None = None
    candle_interval: int | None = None
    preferred_currency: str | None = None
    refresh_rate_ms: int | None = None

    @field_validator("bb_period")
    @classmethod
    def bb_period_min(cls, v: int | None) -> int | None:
        if v is not None and v < 2:
            raise ValueError("bb_period must be >= 2")
        return v

    @field_validator("rsi_period")
    @classmethod
    def rsi_period_min(cls, v: int | None) -> int | None:
        if v is not None and v < 2:
            raise ValueError("rsi_period must be >= 2")
        return v

    @field_validator("stop_loss_pct")
    @classmethod
    def stop_loss_positive(cls, v: float | None) -> float | None:
        if v is not None and v <= 0:
            raise ValueError("stop_loss_pct must be > 0")
        return v

    @field_validator("max_position_pct")
    @classmethod
    def max_position_range(cls, v: float | None) -> float | None:
        if v is not None and (v <= 0 or v > 100):
            raise ValueError(
                "max_position_pct must be between 0 (exclusive) and 100 (inclusive)"
            )
        return v

    @field_validator("max_open_positions")
    @classmethod
    def max_positions_min(cls, v: int | None) -> int | None:
        if v is not None and v < 1:
            raise ValueError("max_open_positions must be >= 1")
        return v

    @field_validator("refresh_rate_ms")
    @classmethod
    def refresh_rate_min(cls, v: int | None) -> int | None:
        if v is not None and v < 500:
            raise ValueError("refresh_rate_ms must be >= 500")
        return v
