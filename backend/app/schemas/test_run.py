"""Pydantic schemas for test run endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TestRunCreate(BaseModel):
    """Request to start a new test run with configurable parameters."""

    # Portfolio settings
    initial_equity: float = Field(
        default=10000.0,
        description="Starting virtual balance in USD for the test run.",
    )
    fee_rate: float = Field(
        default=0.0026,
        description="Exchange fee rate per trade (0.0026 = 0.26% Kraken taker fee).",
    )
    slippage_rate: float = Field(
        default=0.0005,
        description="Simulated slippage rate per trade (0.0005 = 0.05% avg market impact).",
    )

    # Strategy selection (overrides bot default if set)
    strategy: str | None = Field(
        default=None,
        description="Strategy to use: 'mean_reversion', 'rsi_reversal', or 'trend_following'. Defaults to the bot's configured strategy.",
    )

    # Risk parameters (overrides bot defaults if set)
    stop_loss_pct: float | None = Field(
        default=None,
        description="Fixed stop-loss percentage. Ignored when use_atr_stops is True.",
    )
    max_position_size: float | None = Field(
        default=None,
        description="Maximum position size as fraction of equity (0.1 = 10%).",
    )
    risk_per_trade: float = Field(
        default=0.01,
        description="Fraction of equity to risk per trade for dynamic position sizing (0.01 = 1%).",
    )

    # Mean reversion params
    bb_period: int | None = Field(
        default=None,
        description="Bollinger Band lookback period (default: 20). Higher = smoother bands, fewer signals.",
    )
    bb_std: float | None = Field(
        default=None,
        description="Bollinger Band standard deviation multiplier (default: 2.0). Higher = wider bands, fewer but stronger signals.",
    )
    rsi_period: int | None = Field(
        default=None,
        description="RSI calculation period (default: 14). Lower = more responsive, higher = smoother.",
    )
    rsi_overbought: float | None = Field(
        default=None,
        description="RSI threshold for overbought condition (default: 70). Entry trigger for short positions.",
    )
    volume_threshold: float | None = Field(
        default=None,
        description="Volume multiplier for confirmation (default: 1.5). Entry requires volume > this * average.",
    )

    # Trend following params
    fast_ema: int | None = Field(
        default=None,
        description="Fast EMA period for trend following crossover (default: 20).",
    )
    slow_ema: int | None = Field(
        default=None,
        description="Slow EMA period for trend following crossover (default: 50).",
    )
    adx_threshold: float | None = Field(
        default=None,
        description="ADX minimum for trend confirmation (default: 25). Higher = only trade strong trends.",
    )

    # Improvement toggles
    use_atr_stops: bool = Field(
        default=True,
        description="Use ATR-based dynamic stops instead of fixed percentage. Adapts to market volatility.",
    )
    atr_multiplier: float = Field(
        default=2.0,
        description="ATR multiplier for stop distance (default: 2.0). Higher = wider stops, fewer whipsaws.",
    )
    use_trend_filter: bool = Field(
        default=True,
        description="Enable 200-SMA trend filter. Prevents short entries in uptrends.",
    )
    use_regime_detection: bool = Field(
        default=False,
        description="Enable volatility regime detection to auto-switch between mean reversion and trend following.",
    )
    allow_longs: bool = Field(
        default=False,
        description="Allow long (buy) entries in addition to shorts. Required for trend following strategy.",
    )


class TestRunResponse(BaseModel):
    """Full test run details."""

    id: int
    bot_id: int
    status: str
    started_at: datetime
    ended_at: datetime | None = None
    initial_equity: float
    current_equity: float
    peak_equity: float
    total_trades: int
    winning_trades: int
    total_pnl: float
    total_fees: float
    max_drawdown: float
    fee_rate: float
    slippage_rate: float
    win_rate: float = 0.0
    strategy_override: str | None = None
    use_atr_stops: bool = True
    use_trend_filter: bool = True
    use_regime_detection: bool = False
    allow_longs: bool = False
    risk_per_trade: float = 0.01

    model_config = {"from_attributes": True}


class TestRunMetrics(BaseModel):
    """Live metrics for an active test run."""

    current_equity: float
    initial_equity: float
    peak_equity: float
    total_pnl: float
    total_fees: float
    total_trades: int
    winning_trades: int
    win_rate: float
    max_drawdown: float
    sharpe_ratio: float
    open_positions: int
    return_pct: float


class TestRunListResponse(BaseModel):
    """List of test runs."""

    items: list[TestRunResponse]
    total: int
