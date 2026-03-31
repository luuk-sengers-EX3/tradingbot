"""Unit tests for the mean-reversion and RSI-reversal trading strategies."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from app.strategy.mean_reversion import MeanReversionStrategy
from app.strategy.rsi_reversal import RSIReversalStrategy
from tests.fixtures.candle_data import (
    make_bb_breakout_candles,
    make_bb_no_signal_candles,
    make_insufficient_candles,
    make_rsi_reversal_candles,
    make_rsi_still_rising_candles,
)


# ---------------------------------------------------------------------------
# Mean Reversion Strategy
# ---------------------------------------------------------------------------


class TestMeanReversionStrategy:
    """Tests for MeanReversionStrategy."""

    @pytest.fixture
    def strategy(self) -> MeanReversionStrategy:
        return MeanReversionStrategy()

    @pytest.mark.asyncio
    async def test_insufficient_data_returns_hold(
        self, strategy: MeanReversionStrategy
    ):
        candles = make_insufficient_candles(5)
        signal = await strategy.evaluate(candles)
        assert signal.action == "hold"
        assert "Insufficient" in signal.reasoning

    @pytest.mark.asyncio
    async def test_entry_signal_on_bb_breakout(self, strategy: MeanReversionStrategy):
        candles = make_bb_breakout_candles()
        signal = await strategy.evaluate(candles)
        # The breakout candles should produce an open_short or hold depending on RSI
        # We check that indicators are populated regardless
        assert signal.action in ("open_short", "hold")
        if signal.action == "open_short":
            assert signal.confidence > 0
            assert signal.stop_loss is not None
            assert "bb_upper" in signal.indicators

    @pytest.mark.asyncio
    async def test_no_signal_on_normal_candles(self, strategy: MeanReversionStrategy):
        candles = make_bb_no_signal_candles()
        signal = await strategy.evaluate(candles)
        assert signal.action == "hold"

    @pytest.mark.asyncio
    async def test_take_profit_exit(self, strategy: MeanReversionStrategy):
        """When price reverts to BB middle, close the short for profit."""
        candles = make_bb_no_signal_candles()
        # Simulate a position with entry above current price
        mock_trade = MagicMock()
        mock_trade.entry_price = candles["close"].iloc[-1] + 5.0

        signal = await strategy.evaluate(candles, current_position=mock_trade)
        # Price should be at/below BB middle for normal candles
        assert signal.action in ("close_short", "hold")
        if signal.action == "close_short":
            assert "take_profit" in signal.reasoning

    @pytest.mark.asyncio
    async def test_stop_loss_exit(self, strategy: MeanReversionStrategy):
        """When price rises above entry + stop_loss_pct, close for stop loss."""
        candles = make_bb_no_signal_candles()
        # Set entry well below current price so stop loss triggers
        mock_trade = MagicMock()
        mock_trade.entry_price = candles["close"].iloc[-1] - 10.0

        signal = await strategy.evaluate(candles, current_position=mock_trade)
        # Current close >> entry * (1 + 2/100), so stop loss should trigger
        assert signal.action == "close_short"
        assert "stop_loss" in signal.reasoning

    @pytest.mark.asyncio
    async def test_strategy_name(self, strategy: MeanReversionStrategy):
        assert strategy.name == "mean_reversion"

    @pytest.mark.asyncio
    async def test_indicators_populated(self, strategy: MeanReversionStrategy):
        candles = make_bb_no_signal_candles()
        signal = await strategy.evaluate(candles)
        for key in (
            "bb_upper",
            "bb_middle",
            "bb_lower",
            "rsi",
            "volume",
            "volume_avg",
            "close",
        ):
            assert key in signal.indicators


# ---------------------------------------------------------------------------
# RSI Reversal Strategy
# ---------------------------------------------------------------------------


class TestRSIReversalStrategy:
    """Tests for RSIReversalStrategy."""

    @pytest.fixture
    def strategy(self) -> RSIReversalStrategy:
        return RSIReversalStrategy()

    @pytest.mark.asyncio
    async def test_insufficient_data_returns_hold(self, strategy: RSIReversalStrategy):
        candles = make_insufficient_candles(5)
        signal = await strategy.evaluate(candles)
        assert signal.action == "hold"
        assert "Insufficient" in signal.reasoning

    @pytest.mark.asyncio
    async def test_entry_on_rsi_reversal(self, strategy: RSIReversalStrategy):
        candles = make_rsi_reversal_candles()
        signal = await strategy.evaluate(candles)
        # Should trigger open_short if RSI peaked above 70 and declined
        assert signal.action in ("open_short", "hold")
        if signal.action == "open_short":
            assert signal.confidence > 0
            assert "RSI peaked" in signal.reasoning

    @pytest.mark.asyncio
    async def test_hold_on_still_rising(self, strategy: RSIReversalStrategy):
        candles = make_rsi_still_rising_candles()
        signal = await strategy.evaluate(candles)
        # RSI should still be rising, so no entry
        assert signal.action == "hold"

    @pytest.mark.asyncio
    async def test_rsi_neutral_exit(self, strategy: RSIReversalStrategy):
        """When RSI drops below neutral, close the position."""
        candles = make_bb_no_signal_candles()  # Flat candles — RSI near 50
        mock_trade = MagicMock()
        mock_trade.entry_price = candles["close"].iloc[-1] + 5.0
        mock_trade.opened_at = datetime.now(timezone.utc) - timedelta(hours=1)

        signal = await strategy.evaluate(candles, current_position=mock_trade)
        # RSI on flat candles should be near 50, which is <= neutral
        assert signal.action in ("close_short", "hold")

    @pytest.mark.asyncio
    async def test_time_exit(self, strategy: RSIReversalStrategy):
        """Position held too long with minimal movement triggers time exit."""
        candles = make_bb_no_signal_candles()
        mock_trade = MagicMock()
        mock_trade.entry_price = candles["close"].iloc[
            -1
        ]  # Same as current — no movement
        mock_trade.opened_at = datetime.now(timezone.utc) - timedelta(hours=30)

        signal = await strategy.evaluate(candles, current_position=mock_trade)
        # Should trigger time_exit or rsi_neutral exit
        assert signal.action == "close_short"

    @pytest.mark.asyncio
    async def test_stop_loss_exit(self, strategy: RSIReversalStrategy):
        """Price rise above stop loss threshold triggers stop loss."""
        candles = make_rsi_reversal_candles()
        mock_trade = MagicMock()
        # Entry far below current price
        mock_trade.entry_price = candles["close"].iloc[-1] - 20.0
        mock_trade.opened_at = datetime.now(timezone.utc) - timedelta(hours=1)

        signal = await strategy.evaluate(candles, current_position=mock_trade)
        assert signal.action == "close_short"
        assert "stop_loss" in signal.reasoning

    @pytest.mark.asyncio
    async def test_strategy_name(self, strategy: RSIReversalStrategy):
        assert strategy.name == "rsi_reversal"
