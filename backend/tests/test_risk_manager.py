"""Unit tests for the risk manager module."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from app.core.risk_manager import RiskDecision, RiskManager


def _make_signal(pair: str = "XBT/USD", stop_loss: float = 102.0) -> MagicMock:
    """Create a mock signal with the required attributes."""
    signal = MagicMock()
    signal.pair = pair
    signal.stop_loss = stop_loss
    signal.indicators = {"close": 100.0}
    return signal


class TestRiskManager:
    """Tests for RiskManager."""

    @pytest.fixture
    def rm(self) -> RiskManager:
        return RiskManager(
            max_position_pct=5.0,
            max_open_positions=3,
            stop_loss_pct=2.0,
            max_daily_loss_pct=5.0,
            cooldown_minutes=30,
        )

    @pytest.mark.asyncio
    async def test_approval_when_all_clear(self, rm: RiskManager):
        signal = _make_signal()
        decision = await rm.check_trade(signal, equity=10000.0, open_positions=0)
        assert decision.approved is True
        assert "passed" in decision.reason.lower()

    @pytest.mark.asyncio
    async def test_max_positions_rejection(self, rm: RiskManager):
        signal = _make_signal()
        decision = await rm.check_trade(signal, equity=10000.0, open_positions=3)
        assert decision.approved is False
        assert "Maximum open positions" in decision.reason

    @pytest.mark.asyncio
    async def test_kill_switch_triggers(self, rm: RiskManager):
        triggered = rm.check_kill_switch(daily_pnl=-600.0, equity=10000.0)
        assert triggered is True
        assert rm._kill_switch_triggered is True

    @pytest.mark.asyncio
    async def test_kill_switch_blocks_all_trades(self, rm: RiskManager):
        rm._kill_switch_triggered = True
        signal = _make_signal()
        decision = await rm.check_trade(signal, equity=10000.0, open_positions=0)
        assert decision.approved is False
        assert "Kill switch" in decision.reason

    @pytest.mark.asyncio
    async def test_cooldown_rejection(self, rm: RiskManager):
        rm.activate_cooldown("XBT/USD")
        signal = _make_signal(pair="XBT/USD")
        decision = await rm.check_trade(signal, equity=10000.0, open_positions=0)
        assert decision.approved is False
        assert "Cooldown" in decision.reason

    @pytest.mark.asyncio
    async def test_cooldown_expires(self, rm: RiskManager):
        rm._cooldowns["XBT/USD"] = datetime.now(timezone.utc) - timedelta(minutes=1)
        signal = _make_signal(pair="XBT/USD")
        decision = await rm.check_trade(signal, equity=10000.0, open_positions=0)
        assert decision.approved is True

    @pytest.mark.asyncio
    async def test_stop_loss_amendment(self, rm: RiskManager):
        """If signal's stop loss is looser than configured, it should be amended."""
        signal = _make_signal(stop_loss=110.0)  # Very loose stop
        signal.indicators = {"close": 100.0}
        decision = await rm.check_trade(signal, equity=10000.0, open_positions=0)
        assert decision.approved is True
        # The configured stop is 100 * 1.02 = 102, and signal has 110, so amendment expected
        assert decision.amended_stop_loss is not None
        assert decision.amended_stop_loss < 110.0

    @pytest.mark.asyncio
    async def test_daily_pnl_update_and_reset(self, rm: RiskManager):
        rm.update_daily_pnl(-50.0)
        rm.update_daily_pnl(-30.0)
        assert rm._daily_pnl == -80.0
        rm.reset_daily_pnl()
        assert rm._daily_pnl == 0.0

    @pytest.mark.asyncio
    async def test_kill_switch_not_triggered_within_limit(self, rm: RiskManager):
        triggered = rm.check_kill_switch(daily_pnl=-400.0, equity=10000.0)
        assert triggered is False
        assert rm._kill_switch_triggered is False
