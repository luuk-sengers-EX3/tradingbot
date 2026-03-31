"""FastAPI application entry point for kraken-short-bot."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import async_engine


def configure_logging() -> None:
    """Set up application-wide logging format and level."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )


async def _run_schema_migrations() -> None:
    """Create missing tables and add any missing columns to existing tables.

    Uses try/except per statement so that columns that already exist are
    silently skipped — safe to run on every startup.
    """
    from sqlalchemy import text
    from app.database import async_engine
    from app.models import Base  # noqa: F401 — ensures all models are registered
    import app.models.bot  # noqa: F401
    import app.models.decision  # noqa: F401
    import app.models.settings  # noqa: F401
    import app.models.test_run  # noqa: F401
    import app.models.trade  # noqa: F401

    # Create any completely new tables (safe — does not drop existing ones)
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Add columns that may be missing from tables created before these fields existed
    column_migrations = [
        "ALTER TABLE trades ADD COLUMN direction TEXT DEFAULT 'short'",
        "ALTER TABLE bots ADD COLUMN market_type TEXT DEFAULT 'spot'",
        "ALTER TABLE bots ADD COLUMN risk_per_trade REAL DEFAULT 1.0",
        "ALTER TABLE settings ADD COLUMN kraken_futures_api_key TEXT",
        "ALTER TABLE settings ADD COLUMN kraken_futures_api_secret TEXT",
        "ALTER TABLE settings ADD COLUMN refresh_rate_ms INTEGER DEFAULT 2000",
        "ALTER TABLE trades ADD COLUMN stop_loss_price REAL",
        "ALTER TABLE trades ADD COLUMN take_profit_price REAL",
    ]
    async with async_engine.begin() as conn:
        for sql in column_migrations:
            try:
                await conn.execute(text(sql))
            except Exception:
                pass  # Column already exists — ignore


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[type-arg]
    """Application lifespan — initialises the trading engine and bot manager on startup."""
    configure_logging()
    await _run_schema_migrations()
    # Import here to avoid circular imports
    from app.core.bot_manager import BotManager
    from app.core.trading_engine import TradingEngine
    from app.database import async_session_factory

    app.state.trading_engine = TradingEngine()

    bot_manager = BotManager()
    bot_manager.set_db_factory(async_session_factory)
    app.state.bot_manager = bot_manager

    yield

    if app.state.trading_engine._running:
        await app.state.trading_engine.stop()
    await async_engine.dispose()


app = FastAPI(title="kraken-short-bot", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers — import after app creation to avoid circular imports
from app.api import bot, bots, decisions, market, settings as settings_router, trades  # noqa: E402
from app.api.test_runs import router as test_runs_router  # noqa: E402
from app.api.websocket import router as ws_router  # noqa: E402

app.include_router(bot.router, prefix="/api")
app.include_router(bots.router, prefix="/api")
app.include_router(trades.router, prefix="/api")
app.include_router(decisions.router, prefix="/api")
app.include_router(market.router, prefix="/api")
app.include_router(settings_router.router, prefix="/api")
app.include_router(test_runs_router, prefix="/api")
app.include_router(ws_router)


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    from app.schemas.common import success_response

    return success_response({"status": "ok"})
