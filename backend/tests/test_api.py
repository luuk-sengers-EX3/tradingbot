"""API endpoint tests using the test client fixture."""

from __future__ import annotations

import pytest


class TestHealthCheck:
    """Tests for the health check endpoint."""

    @pytest.mark.asyncio
    async def test_health_check(self, test_client):
        resp = await test_client.get("/api/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["status"] == "ok"


class TestSettingsAPI:
    """Tests for the settings endpoints."""

    @pytest.mark.asyncio
    async def test_get_settings_returns_defaults(self, test_client):
        resp = await test_client.get("/api/settings")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["paper_trading"] is True
        assert body["data"]["bb_period"] == 20

    @pytest.mark.asyncio
    async def test_put_settings_updates_and_masks_keys(self, test_client):
        resp = await test_client.put(
            "/api/settings",
            json={
                "kraken_api_key": "test_key_12345678",
                "bb_period": 25,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["bb_period"] == 25
        # Key should be masked
        assert body["data"]["kraken_api_key"].startswith("****")

    @pytest.mark.asyncio
    async def test_put_settings_invalid_params(self, test_client):
        resp = await test_client.put(
            "/api/settings",
            json={
                "bb_period": 1,  # Must be >= 2
            },
        )
        assert resp.status_code == 422


class TestBotControlAPI:
    """Tests for the bot control endpoints."""

    @pytest.mark.asyncio
    async def test_bot_status(self, test_client):
        resp = await test_client.get("/api/bot/status")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["active"] is False

    @pytest.mark.asyncio
    async def test_bot_stop_when_not_running(self, test_client):
        resp = await test_client.post("/api/bot/stop")
        assert resp.status_code == 409


class TestTradesAPI:
    """Tests for the trades endpoints."""

    @pytest.mark.asyncio
    async def test_list_trades_empty(self, test_client):
        resp = await test_client.get("/api/trades")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["total"] == 0
        assert body["data"]["items"] == []

    @pytest.mark.asyncio
    async def test_get_trade_not_found(self, test_client):
        resp = await test_client.get("/api/trades/9999")
        assert resp.status_code == 404


class TestDecisionsAPI:
    """Tests for the decisions endpoints."""

    @pytest.mark.asyncio
    async def test_list_decisions_empty(self, test_client):
        resp = await test_client.get("/api/decisions")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["total"] == 0

    @pytest.mark.asyncio
    async def test_get_decision_not_found(self, test_client):
        resp = await test_client.get("/api/decisions/9999")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_list_decisions_with_filters(self, test_client):
        resp = await test_client.get(
            "/api/decisions?strategy=mean_reversion&pair=XBT/USD"
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
