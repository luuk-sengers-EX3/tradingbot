"""Integration tests for the TradingEngine."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pandas as pd
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.trading_engine import TradingEngine
from app.models import Base
from app.models.settings import BotSettings


@pytest_asyncio.fixture
async def engine_db():
    """Create an in-memory DB with schema for engine tests."""
    eng = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(eng, class_=AsyncSession, expire_on_commit=False)
    # Seed settings row
    async with factory() as session:
        session.add(BotSettings(id=1))
        await session.commit()
    yield factory
    await eng.dispose()


class TestTradingEngine:
    """Tests for TradingEngine lifecycle and behaviour."""

    @pytest.mark.asyncio
    async def test_engine_starts_and_stops(self, engine_db):
        engine = TradingEngine()
        with (
            patch("app.core.trading_engine.KrakenWebSocket") as MockWS,
            patch("app.core.trading_engine.KrakenClient") as MockClient,
        ):
            mock_ws = AsyncMock()
            MockWS.return_value = mock_ws
            mock_client = AsyncMock()
            MockClient.return_value = mock_client

            await engine.start(engine_db)
            assert engine._running is True
            assert engine._started_at is not None

            await engine.stop()
            assert engine._running is False

    @pytest.mark.asyncio
    async def test_engine_running_status(self, engine_db):
        engine = TradingEngine()
        assert engine._running is False

    @pytest.mark.asyncio
    async def test_candle_buffer_update(self):
        engine = TradingEngine()
        candle = {
            "timestamp": 1.0,
            "open": 100,
            "high": 101,
            "low": 99,
            "close": 100.5,
            "volume": 500,
        }
        engine._update_candle_buffer("XBT/USD", candle)
        assert "XBT/USD" in engine._candle_buffers
        assert len(engine._candle_buffers["XBT/USD"]) == 1

    @pytest.mark.asyncio
    async def test_candle_buffer_bounded(self):
        engine = TradingEngine()
        for i in range(600):
            candle = {
                "timestamp": float(i),
                "open": 100,
                "high": 101,
                "low": 99,
                "close": 100,
                "volume": 500,
            }
            engine._update_candle_buffer("XBT/USD", candle)
        assert len(engine._candle_buffers["XBT/USD"]) == 500

    @pytest.mark.asyncio
    async def test_emergency_stop_closes_positions(self, engine_db):
        engine = TradingEngine()
        engine._running = True
        engine._paper_trading = True
        engine._candle_buffers = {
            "XBT/USD": pd.DataFrame(
                [
                    {
                        "timestamp": 1.0,
                        "open": 100,
                        "high": 101,
                        "low": 99,
                        "close": 100.5,
                        "volume": 500,
                    }
                ]
            )
        }

        # Create an open trade
        from app.core import trade_service

        async with engine_db() as db:
            await trade_service.create_trade(
                db,
                pair="XBT/USD",
                strategy="test",
                entry_price=100.0,
                quantity=0.1,
                paper=True,
            )
            await db.commit()

        with (
            patch("app.core.trading_engine.KrakenWebSocket"),
            patch("app.core.trading_engine.KrakenClient"),
            patch.object(engine, "stop", new_callable=AsyncMock),
        ):
            async with engine_db() as db:
                count = await engine.emergency_stop(db)
                await db.commit()

        assert count >= 1

    @pytest.mark.asyncio
    async def test_paper_trading_no_kraken_calls(self, engine_db):
        """In paper mode, no orders should be placed on Kraken."""
        engine = TradingEngine()
        engine._paper_trading = True
        engine._kraken_client = AsyncMock()
        engine._risk_manager = MagicMock()
        engine._risk_manager.activate_cooldown = MagicMock()
        engine._risk_manager.update_daily_pnl = MagicMock()
        engine._db_factory = engine_db

        from app.strategy.base import Signal

        signal = Signal(
            action="open_short",
            confidence=0.8,
            indicators={"close": 100.0},
            reasoning="test",
            stop_loss=102.0,
            strategy="test",
            pair="XBT/USD",
        )
        risk_decision = MagicMock()
        risk_decision.approved = True

        async with engine_db() as db:
            trade = await engine._execute_trade(db, signal, risk_decision, "XBT/USD")
            await db.commit()

        assert trade is not None
        assert trade.paper is True
        engine._kraken_client.add_order.assert_not_called()

    @pytest.mark.asyncio
    async def test_reload_settings_stub(self):
        engine = TradingEngine()
        # Should not raise
        engine.reload_settings(None)

    @pytest.mark.asyncio
    async def test_get_latest_close(self):
        engine = TradingEngine()
        assert engine._get_latest_close("XBT/USD") == 0.0
        engine._update_candle_buffer(
            "XBT/USD",
            {
                "timestamp": 1.0,
                "open": 100,
                "high": 101,
                "low": 99,
                "close": 42.5,
                "volume": 500,
            },
        )
        assert engine._get_latest_close("XBT/USD") == 42.5
