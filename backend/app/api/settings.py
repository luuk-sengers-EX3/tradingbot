"""Settings API routes — GET, PUT, and connection test."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings, Settings
from app.database import get_db
from app.exchange.kraken_client import KrakenClient
from app.models.settings import BotSettings
from app.schemas.common import ApiResponse, error_response, success_response
from app.schemas.settings import SettingsResponse, SettingsUpdate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/settings", tags=["settings"])


async def _get_or_create_settings(db: AsyncSession) -> BotSettings:
    """Fetch the single settings row (id=1) or create one with defaults."""
    result = await db.execute(select(BotSettings).where(BotSettings.id == 1))
    row = result.scalar_one_or_none()
    if row is None:
        row = BotSettings(id=1)
        db.add(row)
        await db.flush()
        await db.refresh(row)
    return row


def _to_response(row: BotSettings, fernet: object) -> SettingsResponse:
    """Convert a BotSettings row to a masked response schema."""
    masked_kraken_key = ""
    masked_kraken_secret = ""
    masked_anthropic_key = ""
    masked_futures_key = ""
    masked_futures_secret = ""

    if row.kraken_api_key:
        try:
            decrypted = BotSettings.decrypt_value(row.kraken_api_key, fernet)
            masked_kraken_key = BotSettings.mask_key(decrypted)
        except Exception:
            masked_kraken_key = "****"
    if row.kraken_api_secret:
        try:
            decrypted = BotSettings.decrypt_value(row.kraken_api_secret, fernet)
            masked_kraken_secret = BotSettings.mask_key(decrypted)
        except Exception:
            masked_kraken_secret = "****"
    if row.anthropic_api_key:
        try:
            decrypted = BotSettings.decrypt_value(row.anthropic_api_key, fernet)
            masked_anthropic_key = BotSettings.mask_key(decrypted)
        except Exception:
            masked_anthropic_key = "****"
    if row.kraken_futures_api_key:
        try:
            decrypted = BotSettings.decrypt_value(row.kraken_futures_api_key, fernet)
            masked_futures_key = BotSettings.mask_key(decrypted)
        except Exception:
            masked_futures_key = "****"
    if row.kraken_futures_api_secret:
        try:
            decrypted = BotSettings.decrypt_value(row.kraken_futures_api_secret, fernet)
            masked_futures_secret = BotSettings.mask_key(decrypted)
        except Exception:
            masked_futures_secret = "****"

    return SettingsResponse(
        kraken_api_key=masked_kraken_key,
        kraken_api_secret=masked_kraken_secret,
        anthropic_api_key=masked_anthropic_key,
        kraken_futures_api_key=masked_futures_key,
        kraken_futures_api_secret=masked_futures_secret,
        max_position_pct=row.max_position_pct,
        max_open_positions=row.max_open_positions,
        stop_loss_pct=row.stop_loss_pct,
        max_daily_loss_pct=row.max_daily_loss_pct,
        cooldown_minutes=row.cooldown_minutes,
        bb_period=row.bb_period,
        bb_std_dev=row.bb_std_dev,
        rsi_period=row.rsi_period,
        rsi_overbought=row.rsi_overbought,
        rsi_neutral=row.rsi_neutral,
        volume_multiplier=row.volume_multiplier,
        active_pairs=row.active_pairs,
        paper_trading=row.paper_trading,
        ai_reasoning_enabled=row.ai_reasoning_enabled,
        candle_interval=row.candle_interval,
        preferred_currency=row.preferred_currency,
    )


@router.get("", response_model=ApiResponse[SettingsResponse])
async def get_settings_endpoint(
    db: AsyncSession = Depends(get_db),
    config: Settings = Depends(get_settings),
) -> ApiResponse[SettingsResponse]:
    """Return the current bot settings with masked API keys."""
    row = await _get_or_create_settings(db)
    fernet = config.get_fernet()
    return success_response(_to_response(row, fernet))


@router.put("", response_model=ApiResponse[SettingsResponse])
async def update_settings_endpoint(
    update: SettingsUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    config: Settings = Depends(get_settings),
) -> ApiResponse[SettingsResponse]:
    """Update bot settings. Encrypts API key fields before storing."""
    row = await _get_or_create_settings(db)
    fernet = config.get_fernet()
    update_data = update.model_dump(exclude_unset=True)

    for field_name, value in update_data.items():
        if field_name in ("kraken_api_key", "kraken_api_secret", "anthropic_api_key", "kraken_futures_api_key", "kraken_futures_api_secret"):
            if value:
                setattr(row, field_name, BotSettings.encrypt_value(value, fernet))
            else:
                setattr(row, field_name, None)
        else:
            setattr(row, field_name, value)

    await db.flush()
    await db.refresh(row)

    # Hot-reload settings on the global engine and all running bot engines
    engine = request.app.state.trading_engine
    if engine._running:
        try:
            engine.reload_settings(row)
        except Exception as exc:
            logger.warning("Hot-reload of global engine settings failed: %s", exc)

    bot_manager = getattr(request.app.state, "bot_manager", None)
    if bot_manager is not None:
        for bot_id in bot_manager.list_running():
            bot_engine = bot_manager.get_engine(bot_id)
            if bot_engine is not None:
                try:
                    bot_engine.reload_settings(row)
                except Exception as exc:
                    logger.warning(
                        "Hot-reload of settings failed for bot %d: %s", bot_id, exc
                    )

    return success_response(_to_response(row, fernet))


@router.post("/test-connection", response_model=ApiResponse)
async def test_connection_endpoint(
    db: AsyncSession = Depends(get_db),
    config: Settings = Depends(get_settings),
) -> ApiResponse:
    """Test the Kraken API connection using stored credentials."""
    row = await _get_or_create_settings(db)
    fernet = config.get_fernet()

    if not row.kraken_api_key or not row.kraken_api_secret:
        return error_response("No Kraken API keys configured.")

    try:
        api_key = BotSettings.decrypt_value(row.kraken_api_key, fernet)
        api_secret = BotSettings.decrypt_value(row.kraken_api_secret, fernet)
    except Exception:
        return error_response("Failed to decrypt stored API keys.")

    client = KrakenClient(api_key=api_key, api_secret=api_secret)
    try:
        ok = await asyncio.wait_for(client.test_connection(), timeout=10.0)
        if ok:
            return success_response({"connected": True})
        return error_response("Connection test failed.")
    except asyncio.TimeoutError:
        return error_response("Connection test timed out after 10 seconds.")
    except Exception as exc:
        return error_response(f"Connection test error: {exc}")
    finally:
        await client.close()
