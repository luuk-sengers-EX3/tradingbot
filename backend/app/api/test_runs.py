"""Test run management API routes."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.bot import Bot
from app.models.trade import Trade
from app.schemas.common import ApiResponse, error_response, success_response
from app.schemas.test_run import TestRunCreate, TestRunResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/bots/{bot_id}/test-runs", tags=["test-runs"])


@router.post("", response_model=ApiResponse)
async def start_test_run(
    bot_id: int,
    payload: TestRunCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Start a new paper-trading test run for a bot.

    This starts the bot in paper-trading mode with a virtual portfolio,
    recording all trades against a TestRun session.
    """
    from app.models.test_run import TestRun

    # Verify bot exists
    result = await db.execute(select(Bot).where(Bot.id == bot_id))
    bot = result.scalar_one_or_none()
    if bot is None:
        raise HTTPException(status_code=404, detail="Bot not found.")

    # Check no active test run for this bot
    result = await db.execute(
        select(TestRun).where(
            TestRun.bot_id == bot_id,
            TestRun.status == "running",
        )
    )
    existing = result.scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail=f"Bot already has an active test run (id={existing.id}). Stop it first.",
        )

    # Create test run record
    config_snapshot = {
        "strategy": bot.strategy,
        "active_pair": bot.active_pair,
        "max_position_size": bot.max_position_size,
        "stop_loss_pct": bot.stop_loss_pct,
        "take_profit_pct": bot.take_profit_pct,
        "rsi_period": bot.rsi_period,
        "rsi_overbought": bot.rsi_overbought,
        "bb_period": bot.bb_period,
        "bb_std": bot.bb_std,
        # Strategy override params
        "strategy_override": payload.strategy,
        "use_atr_stops": payload.use_atr_stops,
        "atr_multiplier": payload.atr_multiplier,
        "use_trend_filter": payload.use_trend_filter,
        "use_regime_detection": payload.use_regime_detection,
        "allow_longs": payload.allow_longs,
        "risk_per_trade": payload.risk_per_trade,
        # Strategy-specific overrides
        "bb_period_override": payload.bb_period,
        "bb_std_override": payload.bb_std,
        "rsi_period_override": payload.rsi_period,
        "rsi_overbought_override": payload.rsi_overbought,
        "volume_threshold": payload.volume_threshold,
        "fast_ema": payload.fast_ema,
        "slow_ema": payload.slow_ema,
        "adx_threshold": payload.adx_threshold,
        "stop_loss_pct_override": payload.stop_loss_pct,
        "max_position_size_override": payload.max_position_size,
    }

    test_run = TestRun(
        bot_id=bot_id,
        status="running",
        started_at=datetime.now(timezone.utc),
        initial_equity=payload.initial_equity,
        current_equity=payload.initial_equity,
        peak_equity=payload.initial_equity,
        fee_rate=payload.fee_rate,
        slippage_rate=payload.slippage_rate,
        config_snapshot=json.dumps(config_snapshot),
        strategy_override=payload.strategy,
        use_atr_stops=payload.use_atr_stops,
        atr_multiplier=payload.atr_multiplier,
        use_trend_filter=payload.use_trend_filter,
        use_regime_detection=payload.use_regime_detection,
        allow_longs=payload.allow_longs,
        risk_per_trade=payload.risk_per_trade,
    )
    db.add(test_run)
    # Ensure paper_trading is forced on
    bot.paper_trading = True
    # Commit the test run and bot update so they are durable before
    # start_bot opens its own session (StaticPool shares one connection,
    # so an inner-session rollback would otherwise undo our flush).
    await db.commit()
    await db.refresh(test_run)

    # Start the bot via BotManager in paper trading mode
    bot_manager = getattr(request.app.state, "bot_manager", None)
    if bot_manager is None:
        raise HTTPException(status_code=503, detail="BotManager not available.")

    try:
        await bot_manager.start_bot(bot_id, test_run_id=test_run.id)
    except ValueError as exc:
        # Bot already running -- attach test run to existing engine
        engine = bot_manager.get_engine(bot_id)
        if engine and engine._running:
            engine._test_run_id = test_run.id
        else:
            # Re-fetch to avoid stale state after inner-session activity
            await db.refresh(test_run)
            test_run.status = "stopped"
            await db.commit()
            raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        # Re-fetch to avoid stale state after inner-session activity
        await db.refresh(test_run)
        test_run.status = "stopped"
        await db.commit()
        logger.error("Failed to start test run for bot %d: %s", bot_id, exc)
        return error_response(f"Failed to start test run: {exc}")

    return success_response(
        TestRunResponse.model_validate(test_run).model_dump(mode="json")
    )


@router.post("/{run_id}/stop", response_model=ApiResponse)
async def stop_test_run(
    bot_id: int,
    run_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Stop an active test run and finalize metrics."""
    from app.models.test_run import TestRun

    result = await db.execute(
        select(TestRun).where(TestRun.id == run_id, TestRun.bot_id == bot_id)
    )
    test_run = result.scalar_one_or_none()
    if test_run is None:
        raise HTTPException(status_code=404, detail="Test run not found.")
    if test_run.status != "running":
        raise HTTPException(status_code=400, detail="Test run is not active.")

    # Stop the bot
    bot_manager = getattr(request.app.state, "bot_manager", None)
    if bot_manager:
        engine = bot_manager.get_engine(bot_id)
        if engine and engine._running:
            # Sync virtual portfolio metrics before stopping
            if hasattr(engine, "_virtual_portfolio") and engine._virtual_portfolio:
                sync_data = engine._virtual_portfolio.get_db_sync_data()
                for key, value in sync_data.items():
                    setattr(test_run, key, value)

            await bot_manager.stop_bot(bot_id)

    test_run.status = "completed"
    test_run.ended_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(test_run)

    response = TestRunResponse.model_validate(test_run).model_dump(mode="json")
    response["win_rate"] = (
        (test_run.winning_trades / test_run.total_trades * 100)
        if test_run.total_trades > 0
        else 0.0
    )
    return success_response(response)


@router.get("", response_model=ApiResponse)
async def list_test_runs(
    bot_id: int,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """List all test runs for a bot, most recent first."""
    from app.models.test_run import TestRun

    result = await db.execute(
        select(TestRun)
        .where(TestRun.bot_id == bot_id)
        .order_by(TestRun.id.desc())
    )
    runs = result.scalars().all()
    items = []
    for r in runs:
        resp = TestRunResponse.model_validate(r).model_dump(mode="json")
        resp["win_rate"] = (
            (r.winning_trades / r.total_trades * 100)
            if r.total_trades > 0
            else 0.0
        )
        items.append(resp)
    return success_response(items)


@router.get("/{run_id}", response_model=ApiResponse)
async def get_test_run(
    bot_id: int,
    run_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Get details of a specific test run, with live metrics if still running."""
    from app.models.test_run import TestRun

    result = await db.execute(
        select(TestRun).where(TestRun.id == run_id, TestRun.bot_id == bot_id)
    )
    test_run = result.scalar_one_or_none()
    if test_run is None:
        raise HTTPException(status_code=404, detail="Test run not found.")

    response = TestRunResponse.model_validate(test_run).model_dump(mode="json")

    # If running, get live metrics from the engine's virtual portfolio
    if test_run.status == "running":
        bot_manager = getattr(request.app.state, "bot_manager", None)
        if bot_manager:
            engine = bot_manager.get_engine(bot_id)
            if engine and hasattr(engine, "_virtual_portfolio") and engine._virtual_portfolio:
                metrics = engine._virtual_portfolio.get_metrics()
                response.update({
                    "current_equity": metrics["current_equity"],
                    "peak_equity": metrics["peak_equity"],
                    "total_pnl": metrics["total_pnl"],
                    "total_fees": metrics["total_fees"],
                    "total_trades": metrics["total_trades"],
                    "winning_trades": metrics["winning_trades"],
                    "win_rate": metrics["win_rate"],
                    "max_drawdown": metrics["max_drawdown"],
                })

    if "win_rate" not in response or response.get("win_rate") == 0.0:
        response["win_rate"] = (
            (test_run.winning_trades / test_run.total_trades * 100)
            if test_run.total_trades > 0
            else 0.0
        )

    return success_response(response)


@router.get("/{run_id}/equity-curve", response_model=ApiResponse)
async def get_equity_curve(
    bot_id: int,
    run_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Get the equity curve data for a test run."""
    from app.models.test_run import TestRun

    result = await db.execute(
        select(TestRun).where(TestRun.id == run_id, TestRun.bot_id == bot_id)
    )
    test_run = result.scalar_one_or_none()
    if test_run is None:
        raise HTTPException(status_code=404, detail="Test run not found.")

    # If running, get live curve from engine
    if test_run.status == "running":
        bot_manager = getattr(request.app.state, "bot_manager", None)
        if bot_manager:
            engine = bot_manager.get_engine(bot_id)
            if engine and hasattr(engine, "_virtual_portfolio") and engine._virtual_portfolio:
                curve_json = engine._virtual_portfolio.get_equity_curve_json()
                return success_response(json.loads(curve_json))

    return success_response(json.loads(test_run.equity_curve))


@router.get("/{run_id}/trades", response_model=ApiResponse)
async def get_test_run_trades(
    bot_id: int,
    run_id: int,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Get all trades associated with a specific test run."""
    from app.schemas.trade import TradeResponse

    result = await db.execute(
        select(Trade)
        .where(Trade.test_run_id == run_id)
        .order_by(Trade.id.desc())
    )
    trades = result.scalars().all()
    return success_response(
        [TradeResponse.model_validate(t).model_dump(mode="json") for t in trades]
    )
