"""Multi-bot management API routes."""

from __future__ import annotations

import json
import logging
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.bot import Bot
from app.schemas.common import ApiResponse, error_response, success_response

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/bots", tags=["bots"])


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class BotCreate(BaseModel):
    name: str = Field(default="Default Bot", description="Display name for this bot.")
    active_pair: str = Field(default="XBT/USD", description="Trading pair (e.g., XBT/USD, ETH/USD).")
    strategy: str = Field(default="mean_reversion", description="Strategy: 'mean_reversion', 'rsi_reversal', or 'trend_following'.")
    max_position_size: float = Field(default=0.1, description="Max position as fraction of equity (0.1 = 10%).")
    stop_loss_pct: float = Field(default=2.0, description="Stop-loss percentage trigger. Used as fallback when ATR stops are disabled.")
    take_profit_pct: float = Field(default=3.0, description="Take-profit percentage target.")
    max_daily_loss: float = Field(default=5.0, description="Daily loss limit (% of equity). Triggers kill switch when exceeded.")
    rsi_period: int = Field(default=14, description="RSI lookback period. Lower = more responsive, higher = smoother.")
    rsi_oversold: float = Field(default=30.0, description="RSI oversold threshold (for future long entries).")
    rsi_overbought: float = Field(default=70.0, description="RSI overbought threshold. Short entry trigger.")
    bb_period: int = Field(default=20, description="Bollinger Band lookback period. Controls band width sensitivity.")
    bb_std: float = Field(default=2.0, description="Bollinger Band standard deviation multiplier.")
    volume_threshold: float = Field(default=1.5, description="Volume must exceed this multiple of average for entry confirmation.")
    fast_ema: int = Field(default=20, description="Fast EMA period for trend following crossover signals.")
    slow_ema: int = Field(default=50, description="Slow EMA period for trend following crossover signals.")
    adx_threshold: float = Field(default=25.0, description="ADX minimum for trend confirmation. Higher = only strong trends.")
    candle_interval: int = Field(default=5, description="Candle timeframe in minutes (5, 15, 60, 240, 1440).")
    initial_equity: float = Field(default=10000.0, description="Starting equity in USD for this bot.")
    risk_per_trade: float = Field(default=1.0, description="Percentage of equity risked per trade (1.0 = 1%). Controls position sizing.")
    paper_trading: bool = Field(default=True, description="Paper trading mode -- no real orders placed.")
    market_type: str = Field(default="spot", description="Market type: 'spot', 'margin', or 'futures'.")


class BotUpdate(BaseModel):
    name: str | None = Field(default=None, description="Display name for this bot.")
    active_pair: str | None = Field(default=None, description="Trading pair (e.g., XBT/USD, ETH/USD).")
    strategy: str | None = Field(default=None, description="Strategy: 'mean_reversion', 'rsi_reversal', or 'trend_following'.")
    max_position_size: float | None = Field(default=None, description="Max position as fraction of equity (0.1 = 10%).")
    stop_loss_pct: float | None = Field(default=None, description="Stop-loss percentage trigger.")
    take_profit_pct: float | None = Field(default=None, description="Take-profit percentage target.")
    max_daily_loss: float | None = Field(default=None, description="Daily loss limit (% of equity).")
    rsi_period: int | None = Field(default=None, description="RSI lookback period.")
    rsi_oversold: float | None = Field(default=None, description="RSI oversold threshold.")
    rsi_overbought: float | None = Field(default=None, description="RSI overbought threshold.")
    bb_period: int | None = Field(default=None, description="Bollinger Band lookback period.")
    bb_std: float | None = Field(default=None, description="Bollinger Band standard deviation.")
    volume_threshold: float | None = Field(default=None, description="Volume confirmation multiplier.")
    fast_ema: int | None = Field(default=None, description="Fast EMA period.")
    slow_ema: int | None = Field(default=None, description="Slow EMA period.")
    adx_threshold: float | None = Field(default=None, description="ADX threshold for trend confirmation.")
    candle_interval: int | None = Field(default=None, description="Candle timeframe in minutes.")
    initial_equity: float | None = Field(default=None, description="Starting equity in USD.")
    risk_per_trade: float | None = Field(default=None, description="Percentage of equity risked per trade.")
    paper_trading: bool | None = Field(default=None, description="Paper trading mode.")
    market_type: str | None = Field(default=None, description="Market type: 'spot', 'margin', or 'futures'.")


class BotResponse(BaseModel):
    id: int
    name: str
    active_pair: str
    strategy: str
    max_position_size: float
    stop_loss_pct: float
    take_profit_pct: float
    max_daily_loss: float
    rsi_period: int
    rsi_oversold: float
    rsi_overbought: float
    bb_period: int
    bb_std: float
    volume_threshold: float
    fast_ema: int
    slow_ema: int
    adx_threshold: float
    candle_interval: int
    initial_equity: float
    risk_per_trade: float = Field(default=1.0)
    paper_trading: bool
    is_active: bool
    market_type: str = "spot"

    model_config = {"from_attributes": True}


class BacktestRequest(BaseModel):
    start_date: date
    end_date: date
    interval: int = 60  # minutes
    fee_rate: float = 0.0026
    slippage_rate: float = 0.0005
    # Strategy param overrides (optional — default to bot's saved config)
    rsi_period: int | None = None
    rsi_overbought: float | None = None
    rsi_oversold: float | None = None
    bb_period: int | None = None
    bb_std: float | None = None
    volume_threshold: float | None = None
    fast_ema: int | None = None
    slow_ema: int | None = None
    adx_threshold: float | None = None
    stop_loss_pct: float | None = None


# ---------------------------------------------------------------------------
# CRUD routes
# ---------------------------------------------------------------------------


@router.get("", response_model=ApiResponse)
async def list_bots(db: AsyncSession = Depends(get_db)) -> ApiResponse:
    """Return all configured bots ordered by id."""
    result = await db.execute(select(Bot).order_by(Bot.id))
    bots = result.scalars().all()
    return success_response([BotResponse.model_validate(b).model_dump() for b in bots])


@router.post("", response_model=ApiResponse)
async def create_bot(
    payload: BotCreate, db: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """Create a new bot with the supplied configuration."""
    bot = Bot(**payload.model_dump())
    db.add(bot)
    await db.flush()
    await db.refresh(bot)
    return success_response(BotResponse.model_validate(bot).model_dump())


@router.get("/{bot_id}", response_model=ApiResponse)
async def get_bot(bot_id: int, db: AsyncSession = Depends(get_db)) -> ApiResponse:
    """Return a single bot by id."""
    result = await db.execute(select(Bot).where(Bot.id == bot_id))
    bot = result.scalar_one_or_none()
    if bot is None:
        raise HTTPException(status_code=404, detail="Bot not found.")
    return success_response(BotResponse.model_validate(bot).model_dump())


@router.put("/{bot_id}", response_model=ApiResponse)
async def update_bot(
    bot_id: int, payload: BotUpdate, db: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """Update one or more fields on an existing bot."""
    result = await db.execute(select(Bot).where(Bot.id == bot_id))
    bot = result.scalar_one_or_none()
    if bot is None:
        raise HTTPException(status_code=404, detail="Bot not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(bot, field, value)
    await db.flush()
    await db.refresh(bot)
    return success_response(BotResponse.model_validate(bot).model_dump())


@router.delete("/{bot_id}", response_model=ApiResponse)
async def delete_bot(
    bot_id: int, request: Request, db: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """Delete a bot. Stops it first if it is currently running."""
    result = await db.execute(select(Bot).where(Bot.id == bot_id))
    bot = result.scalar_one_or_none()
    if bot is None:
        raise HTTPException(status_code=404, detail="Bot not found.")
    # Stop if running
    bot_manager = getattr(request.app.state, "bot_manager", None)
    if bot_manager:
        engine = bot_manager.get_engine(bot_id)
        if engine and engine._running:
            await engine.stop()
    await db.delete(bot)
    return success_response({"deleted": True})


# ---------------------------------------------------------------------------
# Control routes
# ---------------------------------------------------------------------------


@router.post("/{bot_id}/start", response_model=ApiResponse)
async def start_bot(bot_id: int, request: Request) -> ApiResponse:
    """Start the trading engine for a specific bot."""
    bot_manager = getattr(request.app.state, "bot_manager", None)
    if bot_manager is None:
        raise HTTPException(status_code=503, detail="BotManager not available.")
    try:
        await bot_manager.start_bot(bot_id)
        return success_response({"message": f"Bot {bot_id} started."})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to start bot %d: %s", bot_id, exc)
        return error_response(f"Failed to start bot: {exc}")


@router.post("/{bot_id}/stop", response_model=ApiResponse)
async def stop_bot(bot_id: int, request: Request) -> ApiResponse:
    """Stop the running trading engine for a specific bot."""
    bot_manager = getattr(request.app.state, "bot_manager", None)
    if bot_manager is None:
        raise HTTPException(status_code=503, detail="BotManager not available.")
    try:
        await bot_manager.stop_bot(bot_id)
        return success_response({"message": f"Bot {bot_id} stopped."})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to stop bot %d: %s", bot_id, exc)
        return error_response(f"Failed to stop bot: {exc}")


@router.post("/{bot_id}/emergency-stop", response_model=ApiResponse)
async def emergency_stop_bot(
    bot_id: int, request: Request, db: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """Emergency stop — close all open positions for a bot immediately."""
    bot_manager = getattr(request.app.state, "bot_manager", None)
    if bot_manager is None:
        raise HTTPException(status_code=503, detail="BotManager not available.")
    engine = bot_manager.get_engine(bot_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Bot engine not found.")
    count = await engine.emergency_stop(db)
    return success_response(
        {"message": "Emergency stop executed.", "positions_closed": count}
    )


# ---------------------------------------------------------------------------
# Backtest routes
# ---------------------------------------------------------------------------


@router.post("/{bot_id}/backtest", response_model=ApiResponse)
async def run_backtest(
    bot_id: int, payload: BacktestRequest, db: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """Run a historical backtest for a bot and persist the result."""
    from app.core.backtest_service import BacktestService

    result = await db.execute(select(Bot).where(Bot.id == bot_id))
    bot = result.scalar_one_or_none()
    if bot is None:
        raise HTTPException(status_code=404, detail="Bot not found.")
    try:
        service = BacktestService()
        backtest = await service.run(
            db, bot, payload.start_date, payload.end_date, payload.interval,
            fee_rate=payload.fee_rate,
            slippage_rate=payload.slippage_rate,
            overrides=payload.model_dump(exclude_unset=True, exclude={"start_date", "end_date", "interval", "fee_rate", "slippage_rate"}),
        )
        return success_response(
            {
                "id": backtest.id,
                "bot_id": backtest.bot_id,
                "pair": backtest.pair,
                "strategy": backtest.strategy,
                "total_trades": backtest.total_trades,
                "win_rate": backtest.win_rate,
                "total_pnl": backtest.total_pnl,
                "max_drawdown": backtest.max_drawdown,
                "sharpe_ratio": backtest.sharpe_ratio,
                "equity_curve": json.loads(backtest.equity_curve),
                "started_at": backtest.started_at.isoformat(),
                "ended_at": backtest.ended_at.isoformat(),
            }
        )
    except Exception as exc:
        logger.error("Backtest failed for bot %d: %s", bot_id, exc)
        return error_response(f"Backtest failed: {exc}")


@router.get("/{bot_id}/backtests", response_model=ApiResponse)
async def list_backtests(
    bot_id: int, db: AsyncSession = Depends(get_db)
) -> ApiResponse:
    """Return all backtest results for a bot, most recent first."""
    from app.models.backtest import BacktestResult

    result = await db.execute(
        select(BacktestResult)
        .where(BacktestResult.bot_id == bot_id)
        .order_by(BacktestResult.id.desc())
    )
    backtests = result.scalars().all()
    return success_response(
        [
            {
                "id": b.id,
                "bot_id": b.bot_id,
                "pair": b.pair,
                "strategy": b.strategy,
                "total_trades": b.total_trades,
                "win_rate": b.win_rate,
                "total_pnl": b.total_pnl,
                "max_drawdown": b.max_drawdown,
                "sharpe_ratio": b.sharpe_ratio,
                "equity_curve": json.loads(b.equity_curve),
                "started_at": b.started_at.isoformat(),
                "ended_at": b.ended_at.isoformat(),
            }
            for b in backtests
        ]
    )
