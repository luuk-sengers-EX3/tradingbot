"""Bot control API routes — start, stop, status, and emergency stop."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.bot import BotStatusResponse
from app.schemas.common import ApiResponse, error_response, success_response

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/bot", tags=["bot"])


@router.get("/status", response_model=ApiResponse[BotStatusResponse])
async def bot_status(request: Request) -> ApiResponse[BotStatusResponse]:
    """Return the current bot status."""
    engine = request.app.state.trading_engine
    uptime: float | None = None
    if engine._running and engine._started_at:
        uptime = (datetime.now(timezone.utc) - engine._started_at).total_seconds()

    active_pairs = engine._active_pairs if hasattr(engine, "_active_pairs") else []
    open_positions = (
        len(engine._candle_buffers) if hasattr(engine, "_open_positions_count") else 0
    )

    status = BotStatusResponse(
        active=engine._running,
        uptime_seconds=uptime,
        active_pairs=active_pairs,
        paper_trading=getattr(engine, "_paper_trading", True),
        open_positions=open_positions,
    )
    return success_response(status)


@router.post("/start", response_model=ApiResponse)
async def bot_start(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Start the trading bot."""
    engine = request.app.state.trading_engine

    if engine._running:
        raise HTTPException(status_code=409, detail="Bot is already running.")

    # Check for API keys if not in paper mode
    from app.config import settings as config_settings

    if not config_settings.paper_trading:
        if not config_settings.kraken_api_key:
            raise HTTPException(
                status_code=400,
                detail="Kraken API key is required for live trading.",
            )

    from app.database import async_session_factory

    await engine.start(async_session_factory)
    return success_response({"message": "Bot started."})


@router.post("/stop", response_model=ApiResponse)
async def bot_stop(request: Request) -> ApiResponse:
    """Stop the trading bot gracefully."""
    engine = request.app.state.trading_engine

    if not engine._running:
        raise HTTPException(status_code=409, detail="Bot is not running.")

    await engine.stop()
    return success_response({"message": "Bot stopped."})


@router.post("/emergency-stop", response_model=ApiResponse)
async def bot_emergency_stop(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Emergency stop — close all open positions and halt the bot."""
    engine = request.app.state.trading_engine
    count = await engine.emergency_stop(db)
    return success_response(
        {"message": "Emergency stop executed.", "positions_closed": count}
    )
