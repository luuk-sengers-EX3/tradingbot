"""Trend-following strategy using EMA crossover with ADX confirmation."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import pandas as pd
import ta.momentum
import ta.trend
import ta.volatility

from app.strategy.base import BaseStrategy, Signal

if TYPE_CHECKING:
    from app.models.trade import Trade

logger = logging.getLogger(__name__)


class TrendFollowingStrategy(BaseStrategy):
    """Opens positions in the direction of the trend using EMA crossovers,
    confirmed by ADX strength. Supports both long and short entries."""

    def __init__(
        self,
        fast_ema: int = 20,
        slow_ema: int = 50,
        adx_period: int = 14,
        adx_threshold: float = 25.0,
        atr_period: int = 14,
        atr_stop_multiplier: float = 2.5,
        stop_loss_pct: float = 3.0,
        allow_longs: bool = True,
        allow_shorts: bool = True,
    ) -> None:
        self.fast_ema = fast_ema
        self.slow_ema = slow_ema
        self.adx_period = adx_period
        self.adx_threshold = adx_threshold
        self.atr_period = atr_period
        self.atr_stop_multiplier = atr_stop_multiplier
        self.stop_loss_pct = stop_loss_pct
        self.allow_longs = allow_longs
        self.allow_shorts = allow_shorts

    @property
    def name(self) -> str:
        return "trend_following"

    async def evaluate(
        self,
        candles: pd.DataFrame,
        current_position: "Trade | None" = None,
    ) -> Signal:
        required = max(self.slow_ema, self.adx_period, self.atr_period) + 5
        if len(candles) < required:
            return Signal(
                action="hold", confidence=0.0, indicators={},
                reasoning=f"Insufficient data: {len(candles)} candles, need {required}.",
                strategy=self.name,
            )

        close = candles["close"]
        high = candles["high"]
        low = candles["low"]

        # Compute indicators
        fast_ema_series = ta.trend.EMAIndicator(close=close, window=self.fast_ema).ema_indicator()
        slow_ema_series = ta.trend.EMAIndicator(close=close, window=self.slow_ema).ema_indicator()
        adx_ind = ta.trend.ADXIndicator(high=high, low=low, close=close, window=self.adx_period)
        adx_series = adx_ind.adx()
        atr_ind = ta.volatility.AverageTrueRange(high=high, low=low, close=close, window=self.atr_period)
        atr_series = atr_ind.average_true_range()

        latest_close = float(close.iloc[-1])
        fast_ema_val = float(fast_ema_series.iloc[-1])
        slow_ema_val = float(slow_ema_series.iloc[-1])
        prev_fast_ema = float(fast_ema_series.iloc[-2])
        prev_slow_ema = float(slow_ema_series.iloc[-2])
        adx_val = float(adx_series.iloc[-1])
        atr_val = float(atr_series.iloc[-1])

        indicators = {
            "fast_ema": fast_ema_val,
            "slow_ema": slow_ema_val,
            "adx": adx_val,
            "atr": atr_val,
            "close": latest_close,
        }

        # Exit logic
        if current_position is not None:
            entry_price = current_position.entry_price
            # Determine position direction from strategy field or price comparison
            is_short = entry_price > latest_close * 0.95  # rough heuristic

            # ATR trailing stop
            atr_stop_dist = atr_val * self.atr_stop_multiplier

            if is_short:
                stop_price = entry_price + atr_stop_dist
                if latest_close >= stop_price:
                    return Signal(
                        action="close_short", confidence=1.0, indicators=indicators,
                        reasoning=f"ATR stop: price {latest_close:.2f} >= stop {stop_price:.2f}.",
                        strategy=self.name,
                    )
                # Trend reversal exit: fast EMA crosses above slow EMA
                if fast_ema_val > slow_ema_val and prev_fast_ema <= prev_slow_ema:
                    return Signal(
                        action="close_short", confidence=0.8, indicators=indicators,
                        reasoning="Trend reversal: fast EMA crossed above slow EMA.",
                        strategy=self.name,
                    )
            else:
                stop_price = entry_price - atr_stop_dist
                if latest_close <= stop_price:
                    return Signal(
                        action="close_long", confidence=1.0, indicators=indicators,
                        reasoning=f"ATR stop: price {latest_close:.2f} <= stop {stop_price:.2f}.",
                        strategy=self.name,
                    )
                # Trend reversal exit: fast EMA crosses below slow EMA
                if fast_ema_val < slow_ema_val and prev_fast_ema >= prev_slow_ema:
                    return Signal(
                        action="close_long", confidence=0.8, indicators=indicators,
                        reasoning="Trend reversal: fast EMA crossed below slow EMA.",
                        strategy=self.name,
                    )

            return Signal(
                action="hold", confidence=0.5, indicators=indicators,
                reasoning="Position open; trend intact.",
                strategy=self.name,
            )

        # Entry logic - require ADX above threshold for trend strength
        trend_strong = adx_val >= self.adx_threshold
        bullish_cross = fast_ema_val > slow_ema_val and prev_fast_ema <= prev_slow_ema
        bearish_cross = fast_ema_val < slow_ema_val and prev_fast_ema >= prev_slow_ema

        if trend_strong and bullish_cross and self.allow_longs:
            confidence = min(1.0, (adx_val - self.adx_threshold) / 25)
            stop_loss = latest_close - (atr_val * self.atr_stop_multiplier)
            return Signal(
                action="open_long", confidence=confidence, indicators=indicators,
                reasoning=(
                    f"Bullish entry: fast EMA ({fast_ema_val:.2f}) crossed above slow EMA ({slow_ema_val:.2f}), "
                    f"ADX {adx_val:.1f} > {self.adx_threshold}."
                ),
                stop_loss=stop_loss, take_profit=None,
                strategy=self.name,
            )

        if trend_strong and bearish_cross and self.allow_shorts:
            confidence = min(1.0, (adx_val - self.adx_threshold) / 25)
            stop_loss = latest_close + (atr_val * self.atr_stop_multiplier)
            return Signal(
                action="open_short", confidence=confidence, indicators=indicators,
                reasoning=(
                    f"Bearish entry: fast EMA ({fast_ema_val:.2f}) crossed below slow EMA ({slow_ema_val:.2f}), "
                    f"ADX {adx_val:.1f} > {self.adx_threshold}."
                ),
                stop_loss=stop_loss, take_profit=None,
                strategy=self.name,
            )

        reasons = []
        if not trend_strong:
            reasons.append(f"ADX {adx_val:.1f} < {self.adx_threshold} (weak trend)")
        if not bullish_cross and not bearish_cross:
            reasons.append("No EMA crossover detected")
        return Signal(
            action="hold", confidence=0.0, indicators=indicators,
            reasoning="No entry: " + "; ".join(reasons) + "." if reasons else "No entry conditions.",
            strategy=self.name,
        )
