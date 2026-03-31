"""API endpoint tests for the test-runs routes."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.main import app
from app.models.bot import Bot
from app.models.test_run import TestRun
from app.models.trade import Trade


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _seed_bot(db_session) -> Bot:
    """Insert a bot row and return it."""
    bot = Bot(
        name="Test Bot",
        active_pair="XBT/USD",
        strategy="mean_reversion",
        paper_trading=True,
    )
    db_session.add(bot)
    await db_session.flush()
    await db_session.refresh(bot)
    return bot


async def _seed_test_run(
    db_session,
    bot_id: int,
    *,
    status: str = "running",
    initial_equity: float = 10000.0,
    total_trades: int = 0,
    winning_trades: int = 0,
    total_pnl: float = 0.0,
    equity_curve: str = "[]",
) -> TestRun:
    """Insert a test run row and return it."""
    run = TestRun(
        bot_id=bot_id,
        status=status,
        started_at=datetime.now(timezone.utc),
        initial_equity=initial_equity,
        current_equity=initial_equity,
        peak_equity=initial_equity,
        total_trades=total_trades,
        winning_trades=winning_trades,
        total_pnl=total_pnl,
        equity_curve=equity_curve,
    )
    db_session.add(run)
    await db_session.flush()
    await db_session.refresh(run)
    return run


async def _seed_trade(
    db_session,
    test_run_id: int,
    *,
    pair: str = "XBT/USD",
    strategy: str = "mean_reversion",
    entry_price: float = 50000.0,
    quantity: float = 0.001,
    status: str = "open",
    bot_id: int | None = None,
) -> Trade:
    """Insert a trade row linked to a test run."""
    trade = Trade(
        pair=pair,
        strategy=strategy,
        entry_price=entry_price,
        quantity=quantity,
        paper=True,
        status=status,
        opened_at=datetime.now(timezone.utc),
        test_run_id=test_run_id,
        bot_id=bot_id,
    )
    db_session.add(trade)
    await db_session.flush()
    await db_session.refresh(trade)
    return trade


# ---------------------------------------------------------------------------
# Tests: List test runs
# ---------------------------------------------------------------------------


class TestListTestRuns:
    """GET /api/bots/{bot_id}/test-runs"""

    @pytest.mark.asyncio
    async def test_list_empty(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        await db_session.commit()

        resp = await test_client.get(f"/api/bots/{bot.id}/test-runs")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"] == []

    @pytest.mark.asyncio
    async def test_list_returns_runs(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        run = await _seed_test_run(db_session, bot.id, status="completed")
        await db_session.commit()

        resp = await test_client.get(f"/api/bots/{bot.id}/test-runs")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert len(body["data"]) == 1
        assert body["data"][0]["id"] == run.id
        assert body["data"][0]["status"] == "completed"

    @pytest.mark.asyncio
    async def test_list_ordered_most_recent_first(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        run1 = await _seed_test_run(db_session, bot.id, status="completed")
        run2 = await _seed_test_run(db_session, bot.id, status="running")
        await db_session.commit()

        resp = await test_client.get(f"/api/bots/{bot.id}/test-runs")
        body = resp.json()
        ids = [item["id"] for item in body["data"]]
        assert ids == [run2.id, run1.id]


# ---------------------------------------------------------------------------
# Tests: Get single test run
# ---------------------------------------------------------------------------


class TestGetTestRun:
    """GET /api/bots/{bot_id}/test-runs/{run_id}"""

    @pytest.mark.asyncio
    async def test_get_existing_run(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        run = await _seed_test_run(
            db_session, bot.id, status="completed",
            total_trades=5, winning_trades=3, total_pnl=12.5,
        )
        await db_session.commit()

        resp = await test_client.get(
            f"/api/bots/{bot.id}/test-runs/{run.id}"
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        data = body["data"]
        assert data["id"] == run.id
        assert data["bot_id"] == bot.id
        assert data["status"] == "completed"
        assert data["total_trades"] == 5
        assert data["winning_trades"] == 3
        assert data["total_pnl"] == 12.5

    @pytest.mark.asyncio
    async def test_get_nonexistent_run(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        await db_session.commit()

        resp = await test_client.get(f"/api/bots/{bot.id}/test-runs/9999")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_get_run_computes_win_rate(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        run = await _seed_test_run(
            db_session, bot.id, status="completed",
            total_trades=4, winning_trades=3,
        )
        await db_session.commit()

        resp = await test_client.get(
            f"/api/bots/{bot.id}/test-runs/{run.id}"
        )
        body = resp.json()
        assert body["data"]["win_rate"] == 75.0


# ---------------------------------------------------------------------------
# Tests: Start test run
# ---------------------------------------------------------------------------


class TestStartTestRun:
    """POST /api/bots/{bot_id}/test-runs"""

    @pytest.mark.asyncio
    async def test_start_bot_not_found(self, test_client, db_session):
        await db_session.commit()
        resp = await test_client.post(
            "/api/bots/9999/test-runs",
            json={"initial_equity": 10000.0},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_start_conflict_when_already_running(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        await _seed_test_run(db_session, bot.id, status="running")
        await db_session.commit()

        resp = await test_client.post(
            f"/api/bots/{bot.id}/test-runs",
            json={"initial_equity": 10000.0},
        )
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_start_creates_record_with_bot_manager(self, test_client, db_session):
        """When bot_manager is present and start_bot succeeds, the run is created."""
        bot = await _seed_bot(db_session)
        await db_session.commit()

        mock_manager = MagicMock()
        mock_manager.start_bot = AsyncMock()
        app.state.bot_manager = mock_manager

        try:
            resp = await test_client.post(
                f"/api/bots/{bot.id}/test-runs",
                json={"initial_equity": 25000.0},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["success"] is True
            assert body["data"]["initial_equity"] == 25000.0
            assert body["data"]["status"] == "running"
            assert body["data"]["bot_id"] == bot.id
            mock_manager.start_bot.assert_awaited_once()
        finally:
            # Clean up so other tests are not affected
            if hasattr(app.state, "bot_manager"):
                del app.state.bot_manager

    @pytest.mark.asyncio
    async def test_start_no_bot_manager_returns_503(self, test_client, db_session):
        """When bot_manager is not on app.state the endpoint returns 503."""
        bot = await _seed_bot(db_session)
        await db_session.commit()

        # Ensure bot_manager is absent
        if hasattr(app.state, "bot_manager"):
            saved = app.state.bot_manager
            del app.state.bot_manager
        else:
            saved = None

        try:
            resp = await test_client.post(
                f"/api/bots/{bot.id}/test-runs",
                json={"initial_equity": 10000.0},
            )
            assert resp.status_code == 503
        finally:
            if saved is not None:
                app.state.bot_manager = saved


# ---------------------------------------------------------------------------
# Tests: Stop test run
# ---------------------------------------------------------------------------


class TestStopTestRun:
    """POST /api/bots/{bot_id}/test-runs/{run_id}/stop"""

    @pytest.mark.asyncio
    async def test_stop_nonexistent_run(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        await db_session.commit()

        resp = await test_client.post(
            f"/api/bots/{bot.id}/test-runs/9999/stop"
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_stop_already_completed(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        run = await _seed_test_run(db_session, bot.id, status="completed")
        await db_session.commit()

        resp = await test_client.post(
            f"/api/bots/{bot.id}/test-runs/{run.id}/stop"
        )
        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_stop_running_run(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        run = await _seed_test_run(db_session, bot.id, status="running")
        await db_session.commit()

        resp = await test_client.post(
            f"/api/bots/{bot.id}/test-runs/{run.id}/stop"
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["status"] == "completed"
        assert body["data"]["ended_at"] is not None


# ---------------------------------------------------------------------------
# Tests: Equity curve
# ---------------------------------------------------------------------------


class TestEquityCurve:
    """GET /api/bots/{bot_id}/test-runs/{run_id}/equity-curve"""

    @pytest.mark.asyncio
    async def test_equity_curve_not_found(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        await db_session.commit()

        resp = await test_client.get(
            f"/api/bots/{bot.id}/test-runs/9999/equity-curve"
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_equity_curve_returns_stored_data(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        curve_data = json.dumps([
            {"timestamp": "2026-03-24T10:00:00Z", "equity": 10000.0},
            {"timestamp": "2026-03-24T11:00:00Z", "equity": 10050.0},
        ])
        run = await _seed_test_run(
            db_session, bot.id, status="completed", equity_curve=curve_data,
        )
        await db_session.commit()

        resp = await test_client.get(
            f"/api/bots/{bot.id}/test-runs/{run.id}/equity-curve"
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert len(body["data"]) == 2
        assert body["data"][0]["equity"] == 10000.0
        assert body["data"][1]["equity"] == 10050.0


# ---------------------------------------------------------------------------
# Tests: Test run trades
# ---------------------------------------------------------------------------


class TestTestRunTrades:
    """GET /api/bots/{bot_id}/test-runs/{run_id}/trades"""

    @pytest.mark.asyncio
    async def test_trades_empty(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        run = await _seed_test_run(db_session, bot.id)
        await db_session.commit()

        resp = await test_client.get(
            f"/api/bots/{bot.id}/test-runs/{run.id}/trades"
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"] == []

    @pytest.mark.asyncio
    async def test_trades_returns_linked_trades(self, test_client, db_session):
        bot = await _seed_bot(db_session)
        run = await _seed_test_run(db_session, bot.id)
        t1 = await _seed_trade(db_session, run.id, entry_price=50000.0)
        t2 = await _seed_trade(db_session, run.id, entry_price=51000.0)
        await db_session.commit()

        resp = await test_client.get(
            f"/api/bots/{bot.id}/test-runs/{run.id}/trades"
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert len(body["data"]) == 2
        # Most recent first (ordered by id desc)
        assert body["data"][0]["id"] == t2.id
        assert body["data"][1]["id"] == t1.id

    @pytest.mark.asyncio
    async def test_trades_only_for_given_run(self, test_client, db_session):
        """Trades from a different test run should not appear."""
        bot = await _seed_bot(db_session)
        run1 = await _seed_test_run(db_session, bot.id)
        run2 = await _seed_test_run(db_session, bot.id, status="completed")
        await _seed_trade(db_session, run1.id, entry_price=50000.0)
        await _seed_trade(db_session, run2.id, entry_price=51000.0)
        await db_session.commit()

        resp = await test_client.get(
            f"/api/bots/{bot.id}/test-runs/{run1.id}/trades"
        )
        body = resp.json()
        assert len(body["data"]) == 1
        assert body["data"][0]["entry_price"] == 50000.0


# ---------------------------------------------------------------------------
# Tests: TestRun ORM model
# ---------------------------------------------------------------------------


class TestTestRunModel:
    """Basic ORM tests for the TestRun model."""

    @pytest.mark.asyncio
    async def test_create_and_read(self, db_session):
        bot = await _seed_bot(db_session)
        run = TestRun(
            bot_id=bot.id,
            status="running",
            started_at=datetime.now(timezone.utc),
            initial_equity=20000.0,
            current_equity=20000.0,
            peak_equity=20000.0,
        )
        db_session.add(run)
        await db_session.flush()
        await db_session.refresh(run)

        result = await db_session.execute(
            select(TestRun).where(TestRun.id == run.id)
        )
        fetched = result.scalar_one()
        assert fetched.bot_id == bot.id
        assert fetched.status == "running"
        assert fetched.initial_equity == 20000.0

    @pytest.mark.asyncio
    async def test_defaults(self, db_session):
        bot = await _seed_bot(db_session)
        run = TestRun(
            bot_id=bot.id,
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        db_session.add(run)
        await db_session.flush()
        await db_session.refresh(run)

        assert run.initial_equity == 10000.0
        assert run.total_trades == 0
        assert run.winning_trades == 0
        assert run.total_pnl == 0.0
        assert run.max_drawdown == 0.0
        assert run.equity_curve == "[]"
        assert run.fee_rate == pytest.approx(0.0026)
        assert run.slippage_rate == pytest.approx(0.0005)

    @pytest.mark.asyncio
    async def test_trade_relationship(self, db_session):
        bot = await _seed_bot(db_session)
        run = await _seed_test_run(db_session, bot.id)
        await _seed_trade(db_session, run.id, bot_id=bot.id)
        await db_session.commit()

        result = await db_session.execute(
            select(TestRun).where(TestRun.id == run.id)
        )
        fetched = result.scalar_one()
        trades = await db_session.execute(
            select(Trade).where(Trade.test_run_id == fetched.id)
        )
        assert len(trades.scalars().all()) == 1
