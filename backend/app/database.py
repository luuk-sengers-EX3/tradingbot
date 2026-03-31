"""Async SQLAlchemy engine, session factory, and FastAPI database dependency."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Ensure SQLite WAL mode is enabled at the file level before any async access.
# This runs once at import time with a synchronous connection.
# ---------------------------------------------------------------------------
_db_url = settings.database_url
if _db_url.startswith("sqlite"):
    _db_path = _db_url.split("///")[-1] if "///" in _db_url else ""
    if _db_path and _db_path != ":memory:":
        try:
            _conn = sqlite3.connect(_db_path)
            _conn.execute("PRAGMA journal_mode=WAL")
            _conn.execute("PRAGMA busy_timeout=10000")
            _conn.execute("PRAGMA synchronous=NORMAL")
            _conn.close()
            logger.info("SQLite WAL mode enabled for %s", _db_path)
        except Exception as exc:
            logger.warning("Could not set SQLite WAL mode: %s", exc)

# ---------------------------------------------------------------------------
# Async engine — use StaticPool for SQLite to share a single connection
# across all async coroutines, avoiding "database is locked" entirely.
# ---------------------------------------------------------------------------
async_engine = create_async_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False, "timeout": 30},
    poolclass=StaticPool,
)


@event.listens_for(async_engine.sync_engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):  # type: ignore[no-untyped-def]
    """Set pragmas on every new raw connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=10000")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()


async_session_factory = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async database session."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
