"""Unit tests for the paper executor module."""

from __future__ import annotations

import random

import pytest

from app.core.paper_executor import PaperExecutor, PaperFill


class TestPaperFill:
    """Tests for the PaperFill dataclass."""

    def test_dataclass_fields(self):
        fill = PaperFill(
            fill_price=100.0,
            fee=0.26,
            net_cost=99.74,
            slippage_amount=0.05,
        )
        assert fill.fill_price == 100.0
        assert fill.fee == 0.26
        assert fill.net_cost == 99.74
        assert fill.slippage_amount == 0.05


class TestPaperExecutor:
    """Tests for PaperExecutor."""

    @pytest.fixture
    def executor(self) -> PaperExecutor:
        return PaperExecutor(
            fee_rate=0.0026,
            slippage_rate=0.0005,
            slippage_std=0.0003,
        )

    @pytest.fixture
    def deterministic_executor(self) -> PaperExecutor:
        """Executor with zero slippage randomness for deterministic tests."""
        return PaperExecutor(
            fee_rate=0.0026,
            slippage_rate=0.0005,
            slippage_std=0.0,  # No randomness
        )

    def test_default_fee_rate(self):
        executor = PaperExecutor()
        assert executor.fee_rate == 0.0026

    def test_default_slippage_rate(self):
        executor = PaperExecutor()
        assert executor.slippage_rate == 0.0005

    def test_custom_parameters(self):
        executor = PaperExecutor(fee_rate=0.001, slippage_rate=0.001, slippage_std=0.0)
        assert executor.fee_rate == 0.001
        assert executor.slippage_rate == 0.001
        assert executor.slippage_std == 0.0

    def test_sell_fill_price_lower_than_raw(self, deterministic_executor: PaperExecutor):
        """Selling: slippage pushes price down (worse for seller)."""
        fill = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="sell"
        )
        assert fill.fill_price < 50000.0

    def test_buy_fill_price_higher_than_raw(self, deterministic_executor: PaperExecutor):
        """Buying: slippage pushes price up (worse for buyer)."""
        fill = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="buy"
        )
        assert fill.fill_price > 50000.0

    def test_sell_deterministic_slippage(self, deterministic_executor: PaperExecutor):
        """With zero std, slippage should be exactly slippage_rate * price."""
        fill = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="sell"
        )
        expected_slippage = 50000.0 * 0.0005  # 25.0
        assert fill.slippage_amount == pytest.approx(expected_slippage)
        assert fill.fill_price == pytest.approx(50000.0 - expected_slippage)

    def test_buy_deterministic_slippage(self, deterministic_executor: PaperExecutor):
        """With zero std, slippage should be exactly slippage_rate * price."""
        fill = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="buy"
        )
        expected_slippage = 50000.0 * 0.0005  # 25.0
        assert fill.slippage_amount == pytest.approx(expected_slippage)
        assert fill.fill_price == pytest.approx(50000.0 + expected_slippage)

    def test_fee_calculation_sell(self, deterministic_executor: PaperExecutor):
        fill = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="sell"
        )
        expected_notional = fill.fill_price * 1.0
        expected_fee = expected_notional * 0.0026
        assert fill.fee == pytest.approx(expected_fee)

    def test_fee_calculation_buy(self, deterministic_executor: PaperExecutor):
        fill = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="buy"
        )
        expected_notional = fill.fill_price * 1.0
        expected_fee = expected_notional * 0.0026
        assert fill.fee == pytest.approx(expected_fee)

    def test_net_cost_sell(self, deterministic_executor: PaperExecutor):
        """Sell net cost = notional - fee (we receive less due to fees)."""
        fill = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="sell"
        )
        expected_notional = fill.fill_price * 1.0
        assert fill.net_cost == pytest.approx(expected_notional - fill.fee)

    def test_net_cost_buy(self, deterministic_executor: PaperExecutor):
        """Buy net cost = notional + fee (we pay more due to fees)."""
        fill = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="buy"
        )
        expected_notional = fill.fill_price * 1.0
        assert fill.net_cost == pytest.approx(expected_notional + fill.fee)

    def test_quantity_scales_fee(self, deterministic_executor: PaperExecutor):
        fill_1 = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=1.0, direction="sell"
        )
        fill_2 = deterministic_executor.simulate_fill(
            raw_price=50000.0, quantity=2.0, direction="sell"
        )
        assert fill_2.fee == pytest.approx(fill_1.fee * 2.0)

    def test_slippage_non_negative(self, executor: PaperExecutor):
        """Slippage should never be negative (clamped at 0)."""
        random.seed(42)
        for _ in range(100):
            fill = executor.simulate_fill(
                raw_price=50000.0, quantity=1.0, direction="sell"
            )
            assert fill.slippage_amount >= 0.0

    def test_random_slippage_varies(self, executor: PaperExecutor):
        """With non-zero std, fills should vary across invocations."""
        random.seed(123)
        fills = [
            executor.simulate_fill(raw_price=50000.0, quantity=1.0, direction="sell")
            for _ in range(10)
        ]
        prices = [f.fill_price for f in fills]
        assert len(set(prices)) > 1, "All fill prices are identical; expected variation"


class TestCalculateShortPnl:
    """Tests for the calculate_short_pnl method."""

    @pytest.fixture
    def executor(self) -> PaperExecutor:
        return PaperExecutor(fee_rate=0.0026, slippage_rate=0.0005, slippage_std=0.0)

    def test_profitable_short(self, executor: PaperExecutor):
        """Short opened at high price, closed at lower price = profit."""
        entry = executor.simulate_fill(raw_price=50000.0, quantity=1.0, direction="sell")
        exit_ = executor.simulate_fill(raw_price=48000.0, quantity=1.0, direction="buy")
        pnl = executor.calculate_short_pnl(entry, exit_, quantity=1.0)
        # Gross: ~50000 - ~48000 = ~2000, minus fees on both sides
        assert pnl > 0.0

    def test_losing_short(self, executor: PaperExecutor):
        """Short opened at low price, closed at higher price = loss."""
        entry = executor.simulate_fill(raw_price=50000.0, quantity=1.0, direction="sell")
        exit_ = executor.simulate_fill(raw_price=52000.0, quantity=1.0, direction="buy")
        pnl = executor.calculate_short_pnl(entry, exit_, quantity=1.0)
        assert pnl < 0.0

    def test_breakeven_still_loses_to_fees(self, executor: PaperExecutor):
        """Even if price doesn't move, fees and slippage cause a loss."""
        entry = executor.simulate_fill(raw_price=50000.0, quantity=1.0, direction="sell")
        exit_ = executor.simulate_fill(raw_price=50000.0, quantity=1.0, direction="buy")
        pnl = executor.calculate_short_pnl(entry, exit_, quantity=1.0)
        # Slippage on both sides + fees = net loss
        assert pnl < 0.0

    def test_pnl_formula_matches_manual(self, executor: PaperExecutor):
        """Verify the P&L formula: (entry_fill - exit_fill) * qty - fees."""
        entry = executor.simulate_fill(raw_price=50000.0, quantity=1.0, direction="sell")
        exit_ = executor.simulate_fill(raw_price=49000.0, quantity=1.0, direction="buy")
        pnl = executor.calculate_short_pnl(entry, exit_, quantity=1.0)
        expected = (entry.fill_price - exit_.fill_price) * 1.0 - entry.fee - exit_.fee
        assert pnl == pytest.approx(expected)

    def test_pnl_scales_with_quantity(self, executor: PaperExecutor):
        """Doubling quantity should roughly double the P&L."""
        entry = executor.simulate_fill(raw_price=50000.0, quantity=1.0, direction="sell")
        exit_ = executor.simulate_fill(raw_price=49000.0, quantity=1.0, direction="buy")
        pnl_1 = executor.calculate_short_pnl(entry, exit_, quantity=1.0)

        entry_2 = executor.simulate_fill(raw_price=50000.0, quantity=2.0, direction="sell")
        exit_2 = executor.simulate_fill(raw_price=49000.0, quantity=2.0, direction="buy")
        pnl_2 = executor.calculate_short_pnl(entry_2, exit_2, quantity=2.0)

        assert pnl_2 == pytest.approx(pnl_1 * 2.0, rel=0.01)
