"""Time-series momentum strategy — trades in the direction of recent returns."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd
import ta.volatility

from app.strategy.base import BaseStrategy, Signal

if TYPE_CHECKING:
    from app.models.trade import Trade

logger = logging.getLogger(__name__)


class MomentumStrategy(BaseStrategy):
    """Enters positions in the direction of recent price momentum.

    Uses a lookback window to measure returns. If returns over the
    lookback period are positive and exceed a threshold, go long.
    If negative and exceed threshold, go short.

    Position sizing signal is inversely proportional to volatility
    (risk parity approach).
    """

    def __init__(
        self,
        lookback_period: int = 20,
        signal_threshold: float = 0.02,
        atr_period: int = 14,
        atr_stop_multiplier: float = 2.5,
        stop_loss_pct: float = 3.0,
        allow_longs: bool = True,
        allow_shorts: bool = True,
        use_volatility_scaling: bool = True,
    ) -> None:
        self.lookback_period = lookback_period
        self.signal_threshold = signal_threshold
        self.atr_period = atr_period
        self.atr_stop_multiplier = atr_stop_multiplier
        self.stop_loss_pct = stop_loss_pct
        self.allow_longs = allow_longs
        self.allow_shorts = allow_shorts
        self.use_volatility_scaling = use_volatility_scaling

    @property
    def name(self) -> str:
        return "momentum"

    async def evaluate(
        self,
        candles: pd.DataFrame,
        current_position: "Trade | None" = None,
    ) -> Signal:
        required = max(self.lookback_period, self.atr_period) + 5
        if len(candles) < required:
            return Signal(
                action="hold", confidence=0.0, indicators={},
                reasoning=f"Insufficient data: {len(candles)} candles, need {required}.",
                strategy=self.name,
            )

        close = candles["close"]
        high = candles["high"]
        low = candles["low"]

        # Calculate momentum signal: return over lookback period
        current_price = float(close.iloc[-1])
        lookback_price = float(close.iloc[-self.lookback_period])
        momentum_return = (current_price - lookback_price) / lookback_price

        # Calculate ATR for stops and volatility scaling
        atr_ind = ta.volatility.AverageTrueRange(
            high=high, low=low, close=close, window=self.atr_period
        )
        atr_val = float(atr_ind.average_true_range().iloc[-1])

        # Volatility-scaled signal strength
        returns = close.pct_change().dropna().tail(self.lookback_period)
        vol = float(returns.std()) if len(returns) > 1 else 0.01
        vol_scaled_signal = momentum_return / vol if vol > 0 else 0.0

        indicators = {
            "close": current_price,
            "lookback_price": lookback_price,
            "momentum_return": momentum_return,
            "atr": atr_val,
            "volatility": vol,
            "vol_scaled_signal": vol_scaled_signal,
        }

        # Exit logic
        if current_position is not None:
            entry_price = current_position.entry_price
            is_long = entry_price < current_price * 1.05  # heuristic

            atr_stop = atr_val * self.atr_stop_multiplier

            if is_long:
                # Exit long: momentum reversed or stop hit
                if momentum_return < 0:
                    return Signal(
                        action="close_long", confidence=0.7, indicators=indicators,
                        reasoning=f"Momentum reversed: {self.lookback_period}-period return {momentum_return:.4f} turned negative.",
                        strategy=self.name,
                    )
                stop_price = entry_price - atr_stop
                if current_price <= stop_price:
                    return Signal(
                        action="close_long", confidence=1.0, indicators=indicators,
                        reasoning=f"ATR stop: price {current_price:.2f} <= stop {stop_price:.2f}.",
                        strategy=self.name,
                    )
            else:
                # Exit short: momentum reversed or stop hit
                if momentum_return > 0:
                    return Signal(
                        action="close_short", confidence=0.7, indicators=indicators,
                        reasoning=f"Momentum reversed: {self.lookback_period}-period return {momentum_return:.4f} turned positive.",
                        strategy=self.name,
                    )
                stop_price = entry_price + atr_stop
                if current_price >= stop_price:
                    return Signal(
                        action="close_short", confidence=1.0, indicators=indicators,
                        reasoning=f"ATR stop: price {current_price:.2f} >= stop {stop_price:.2f}.",
                        strategy=self.name,
                    )

            return Signal(
                action="hold", confidence=0.5, indicators=indicators,
                reasoning=f"Momentum position open. Return: {momentum_return:.4f}, signal: {vol_scaled_signal:.2f}.",
                strategy=self.name,
            )

        # Entry logic
        # Require momentum return to exceed threshold
        if momentum_return > self.signal_threshold and self.allow_longs:
            confidence = min(1.0, abs(vol_scaled_signal) / 3.0)
            stop_loss = current_price - (atr_val * self.atr_stop_multiplier)
            return Signal(
                action="open_long", confidence=confidence, indicators=indicators,
                reasoning=(
                    f"Bullish momentum: {self.lookback_period}-period return {momentum_return:.4f} > "
                    f"threshold {self.signal_threshold}. Vol-scaled signal: {vol_scaled_signal:.2f}."
                ),
                stop_loss=stop_loss,
                strategy=self.name,
            )

        if momentum_return < -self.signal_threshold and self.allow_shorts:
            confidence = min(1.0, abs(vol_scaled_signal) / 3.0)
            stop_loss = current_price + (atr_val * self.atr_stop_multiplier)
            return Signal(
                action="open_short", confidence=confidence, indicators=indicators,
                reasoning=(
                    f"Bearish momentum: {self.lookback_period}-period return {momentum_return:.4f} < "
                    f"-{self.signal_threshold}. Vol-scaled signal: {vol_scaled_signal:.2f}."
                ),
                stop_loss=stop_loss,
                strategy=self.name,
            )

        return Signal(
            action="hold", confidence=0.0, indicators=indicators,
            reasoning=(
                f"Momentum below threshold: return {momentum_return:.4f}, "
                f"threshold +/-{self.signal_threshold}."
            ),
            strategy=self.name,
        )
