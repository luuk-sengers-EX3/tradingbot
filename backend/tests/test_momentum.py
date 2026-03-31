"""Unit tests for the time-series momentum trading strategy."""

from __future__ import annotations

from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest

from app.strategy.momentum import MomentumStrategy
from tests.fixtures.candle_data import make_candles, make_insufficient_candles


# ---------------------------------------------------------------------------
# Helpers — deterministic candle generators for momentum scenarios
# ---------------------------------------------------------------------------

def _make_bullish_momentum_candles(
    n: int = 30, base: float = 100.0, drift: float = 0.5,
) -> pd.DataFrame:
    """Generate *n* candles with a strong upward trend.

    The per-candle drift ensures the lookback return exceeds the default
    signal_threshold of 0.02 (2%).
    """
    np.random.seed(42)
    closes = base + np.cumsum(np.random.normal(drift, 0.3, n))
    opens = np.roll(closes, 1)
    opens[0] = base
    highs = np.maximum(opens, closes) + np.abs(np.random.normal(0, 0.15, n))
    lows = np.minimum(opens, closes) - np.abs(np.random.normal(0, 0.15, n))
    volumes = np.abs(np.random.normal(1000, 100, n))

    return pd.DataFrame({
        "timestamp": np.arange(n, dtype=float),
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": volumes,
    })


def _make_bearish_momentum_candles(
    n: int = 30, base: float = 100.0, drift: float = -0.5,
) -> pd.DataFrame:
    """Generate *n* candles with a strong downward trend."""
    np.random.seed(42)
    closes = base + np.cumsum(np.random.normal(drift, 0.3, n))
    opens = np.roll(closes, 1)
    opens[0] = base
    highs = np.maximum(opens, closes) + np.abs(np.random.normal(0, 0.15, n))
    lows = np.minimum(opens, closes) - np.abs(np.random.normal(0, 0.15, n))
    volumes = np.abs(np.random.normal(1000, 100, n))

    return pd.DataFrame({
        "timestamp": np.arange(n, dtype=float),
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": volumes,
    })


def _make_flat_candles(n: int = 30, base: float = 100.0) -> pd.DataFrame:
    """Generate *n* candles oscillating around *base* with near-zero drift."""
    np.random.seed(42)
    closes = base + np.random.normal(0, 0.1, n)
    opens = np.roll(closes, 1)
    opens[0] = base
    highs = np.maximum(opens, closes) + 0.05
    lows = np.minimum(opens, closes) - 0.05
    volumes = np.abs(np.random.normal(1000, 100, n))

    return pd.DataFrame({
        "timestamp": np.arange(n, dtype=float),
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": volumes,
    })


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestMomentumStrategy:
    """Tests for MomentumStrategy."""

    @pytest.fixture
    def strategy(self) -> MomentumStrategy:
        return MomentumStrategy()

    # -- name --

    @pytest.mark.asyncio
    async def test_strategy_name(self, strategy: MomentumStrategy):
        assert strategy.name == "momentum"

    # -- insufficient data --

    @pytest.mark.asyncio
    async def test_insufficient_data_returns_hold(self, strategy: MomentumStrategy):
        candles = make_insufficient_candles(5)
        signal = await strategy.evaluate(candles)
        assert signal.action == "hold"
        assert signal.confidence == 0.0
        assert "Insufficient" in signal.reasoning

    # -- bullish entry --

    @pytest.mark.asyncio
    async def test_bullish_entry_above_threshold(self, strategy: MomentumStrategy):
        candles = _make_bullish_momentum_candles()
        signal = await strategy.evaluate(candles)
        assert signal.action == "open_long"
        assert signal.confidence > 0
        assert signal.stop_loss is not None
        assert "Bullish momentum" in signal.reasoning
        assert signal.strategy == "momentum"
        # Verify indicators are populated
        for key in ("close", "lookback_price", "momentum_return", "atr", "volatility"):
            assert key in signal.indicators

    # -- bearish entry --

    @pytest.mark.asyncio
    async def test_bearish_entry_below_threshold(self, strategy: MomentumStrategy):
        candles = _make_bearish_momentum_candles()
        signal = await strategy.evaluate(candles)
        assert signal.action == "open_short"
        assert signal.confidence > 0
        assert signal.stop_loss is not None
        assert "Bearish momentum" in signal.reasoning
        assert signal.strategy == "momentum"

    # -- hold when within threshold --

    @pytest.mark.asyncio
    async def test_hold_when_within_threshold(self, strategy: MomentumStrategy):
        candles = _make_flat_candles()
        signal = await strategy.evaluate(candles)
        assert signal.action == "hold"
        assert "threshold" in signal.reasoning.lower()

    # -- exit on reversal (long) --

    @pytest.mark.asyncio
    async def test_exit_long_on_momentum_reversal(self, strategy: MomentumStrategy):
        """A long position should close when momentum turns negative."""
        candles = _make_bearish_momentum_candles()
        mock_trade = MagicMock()
        # Entry price below current price so the heuristic identifies it as long
        mock_trade.entry_price = float(candles["close"].iloc[-1]) * 0.90

        signal = await strategy.evaluate(candles, current_position=mock_trade)
        assert signal.action == "close_long"
        assert "reversed" in signal.reasoning.lower() or "stop" in signal.reasoning.lower()

    # -- exit on reversal (short) --

    @pytest.mark.asyncio
    async def test_exit_short_on_momentum_reversal(self, strategy: MomentumStrategy):
        """A short position should close when momentum turns positive."""
        candles = _make_bullish_momentum_candles()
        mock_trade = MagicMock()
        # Entry price far above current price so the heuristic identifies it as short
        mock_trade.entry_price = float(candles["close"].iloc[-1]) * 1.50

        signal = await strategy.evaluate(candles, current_position=mock_trade)
        assert signal.action == "close_short"
        assert "reversed" in signal.reasoning.lower() or "stop" in signal.reasoning.lower()

    # -- allow_longs / allow_shorts flags --

    @pytest.mark.asyncio
    async def test_longs_disabled_holds_on_bullish(self):
        strategy = MomentumStrategy(allow_longs=False)
        candles = _make_bullish_momentum_candles()
        signal = await strategy.evaluate(candles)
        # With longs disabled, bullish momentum should not open_long
        assert signal.action in ("hold", "open_short")
        assert signal.action != "open_long"

    @pytest.mark.asyncio
    async def test_shorts_disabled_holds_on_bearish(self):
        strategy = MomentumStrategy(allow_shorts=False)
        candles = _make_bearish_momentum_candles()
        signal = await strategy.evaluate(candles)
        # With shorts disabled, bearish momentum should not open_short
        assert signal.action in ("hold", "open_long")
        assert signal.action != "open_short"

    # -- hold when position is open and momentum intact --

    @pytest.mark.asyncio
    async def test_hold_when_position_open_and_momentum_intact(
        self, strategy: MomentumStrategy,
    ):
        """With an open position and consistent momentum, the strategy holds."""
        candles = _make_bullish_momentum_candles()
        mock_trade = MagicMock()
        # Entry price slightly below current — long position, momentum intact
        mock_trade.entry_price = float(candles["close"].iloc[-1]) * 0.95

        signal = await strategy.evaluate(candles, current_position=mock_trade)
        assert signal.action == "hold"
        assert signal.confidence == 0.5
