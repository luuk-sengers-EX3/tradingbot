"""Tests for the VirtualPortfolio service."""

from __future__ import annotations

import json

import pytest

from app.core.virtual_portfolio import VirtualPortfolio


class TestVirtualPortfolio:
    """Unit tests for VirtualPortfolio."""

    def test_initial_state(self):
        vp = VirtualPortfolio(initial_equity=10000.0)
        assert vp.current_equity == 10000.0
        assert vp.total_pnl == 0.0
        assert vp.win_rate == 0.0
        assert vp.max_drawdown == 0.0
        assert vp._total_trades == 0

    def test_open_position_increases_cash(self):
        """Opening a short adds proceeds (minus fee) to cash."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        vp.open_position(
            trade_id=1, pair="XBT/USD", strategy="mean_reversion",
            fill_price=50000.0, quantity=0.001, fee=0.13,
        )
        # Cash = 10000 + (50000 * 0.001) - 0.13 = 10000 + 50 - 0.13 = 10049.87
        assert abs(vp._cash - 10049.87) < 0.01
        assert len(vp._positions) == 1

    def test_close_position_returns_pnl(self):
        """Closing a short deducts buyback cost and returns net P&L."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        vp.open_position(
            trade_id=1, pair="XBT/USD", strategy="mean_reversion",
            fill_price=50000.0, quantity=0.001, fee=0.13,
        )
        pnl = vp.close_position(trade_id=1, fill_price=49000.0, fee=0.127)
        # gross_pnl = (50000 - 49000) * 0.001 = 1.0
        # net_pnl = 1.0 - 0.13 - 0.127 = 0.743
        assert abs(pnl - 0.743) < 0.01
        assert vp._total_trades == 1
        assert vp._winning_trades == 1

    def test_losing_trade(self):
        """A losing short results in negative P&L."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        vp.open_position(
            trade_id=1, pair="XBT/USD", strategy="mean_reversion",
            fill_price=50000.0, quantity=0.001, fee=0.13,
        )
        pnl = vp.close_position(trade_id=1, fill_price=51000.0, fee=0.133)
        # gross_pnl = (50000 - 51000) * 0.001 = -1.0
        # net_pnl = -1.0 - 0.13 - 0.133 = -1.263
        assert pnl < 0
        assert vp._winning_trades == 0

    def test_close_unknown_position(self):
        """Closing a non-existent trade returns None."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        pnl = vp.close_position(trade_id=999, fill_price=50000.0, fee=0.0)
        assert pnl is None

    def test_win_rate_percentage(self):
        """Win rate is computed as percentage."""
        vp = VirtualPortfolio(initial_equity=100000.0)
        # Win
        vp.open_position(1, "XBT/USD", "s", 50000.0, 0.001, 0.0)
        vp.close_position(1, 49000.0, 0.0)
        # Loss
        vp.open_position(2, "XBT/USD", "s", 50000.0, 0.001, 0.0)
        vp.close_position(2, 51000.0, 0.0)
        assert vp.win_rate == 50.0

    def test_max_drawdown_tracked(self):
        """Max drawdown increases when equity drops below peak."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        # Losing trade causes drawdown
        vp.open_position(1, "XBT/USD", "s", 50000.0, 0.01, 0.0)
        vp.close_position(1, 52000.0, 0.0)  # loss = -20.0
        assert vp.max_drawdown > 0.0

    def test_equity_curve_grows(self):
        """Equity curve has more points after trades."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        initial_len = len(vp._equity_curve)
        vp.open_position(1, "XBT/USD", "s", 50000.0, 0.001, 0.0)
        vp.close_position(1, 49000.0, 0.0)
        assert len(vp._equity_curve) > initial_len

    def test_get_equity_curve_json(self):
        """Equity curve JSON is valid."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        curve = json.loads(vp.get_equity_curve_json())
        assert isinstance(curve, list)
        assert len(curve) >= 1
        assert "timestamp" in curve[0]
        assert "equity" in curve[0]

    def test_get_db_sync_data(self):
        """DB sync data has all required keys."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        data = vp.get_db_sync_data()
        expected_keys = {
            "current_equity", "peak_equity", "total_trades",
            "winning_trades", "total_pnl", "total_fees",
            "max_drawdown", "equity_curve",
        }
        assert set(data.keys()) == expected_keys

    def test_get_metrics(self):
        """Metrics dict has all required keys."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        m = vp.get_metrics()
        assert m["initial_equity"] == 10000.0
        assert m["current_equity"] == 10000.0
        assert m["open_positions"] == 0
        assert "sharpe_ratio" in m

    def test_mark_price_updates_equity_curve(self):
        """update_mark_price records an equity snapshot."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        initial_len = len(vp._equity_curve)
        vp.update_mark_price("XBT/USD", 50000.0)
        assert len(vp._equity_curve) > initial_len

    def test_sharpe_ratio_requires_two_trades(self):
        """Sharpe ratio is 0 with fewer than 2 trades."""
        vp = VirtualPortfolio(initial_equity=100000.0)
        vp.open_position(1, "XBT/USD", "s", 50000.0, 0.001, 0.0)
        vp.close_position(1, 49000.0, 0.0)
        assert vp.sharpe_ratio == 0.0  # only 1 trade

    def test_total_fees_tracked(self):
        """Fees accumulate across open and close."""
        vp = VirtualPortfolio(initial_equity=10000.0)
        vp.open_position(1, "XBT/USD", "s", 50000.0, 0.001, fee=0.13)
        vp.close_position(1, 49000.0, fee=0.127)
        assert abs(vp._total_fees - 0.257) < 0.01
