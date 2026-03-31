"""Mean reversion short-selling strategy using Bollinger Bands, RSI, and volume."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import pandas as pd
import ta.momentum
import ta.volatility

from app.strategy.base import BaseStrategy, Signal

if TYPE_CHECKING:
    from app.models.trade import Trade

logger = logging.getLogger(__name__)


class MeanReversionStrategy(BaseStrategy):
    """Opens short positions when price breaks above the upper Bollinger Band
    with elevated RSI and above-average volume, expecting reversion to the mean."""

    def __init__(
        self,
        bb_period: int = 20,
        bb_std_dev: float = 2.0,
        rsi_period: int = 14,
        rsi_threshold: float = 65.0,
        volume_multiplier: float = 1.5,
        stop_loss_pct: float = 2.0,
        use_atr_stops: bool = True,
        atr_multiplier: float = 2.0,
        trend_filter: bool = True,
        trend_sma_period: int = 200,
    ) -> None:
        self.bb_period = bb_period
        self.bb_std_dev = bb_std_dev
        self.rsi_period = rsi_period
        self.rsi_threshold = rsi_threshold
        self.volume_multiplier = volume_multiplier
        self.stop_loss_pct = stop_loss_pct
        self.use_atr_stops = use_atr_stops
        self.atr_multiplier = atr_multiplier
        self.trend_filter = trend_filter
        self.trend_sma_period = trend_sma_period

    @property
    def name(self) -> str:
        """Human-readable strategy name."""
        return "mean_reversion"

    async def evaluate(
        self,
        candles: pd.DataFrame,
        current_position: "Trade | None" = None,
    ) -> Signal:
        """Evaluate the current market for a mean-reversion short opportunity."""
        required = max(self.bb_period, self.rsi_period)
        if len(candles) < required:
            return Signal(
                action="hold",
                confidence=0.0,
                indicators={},
                reasoning=f"Insufficient data: {len(candles)} candles, need {required}.",
                strategy=self.name,
            )

        # Compute indicators
        bb = ta.volatility.BollingerBands(
            close=candles["close"], window=self.bb_period, window_dev=self.bb_std_dev
        )
        bb_upper = bb.bollinger_hband()
        bb_middle = bb.bollinger_mavg()
        bb_lower = bb.bollinger_lband()

        rsi_indicator = ta.momentum.RSIIndicator(
            close=candles["close"], window=self.rsi_period
        )
        rsi_series = rsi_indicator.rsi()

        # Compute ATR for dynamic stops
        atr_ind = ta.volatility.AverageTrueRange(
            high=candles["high"], low=candles["low"], close=candles["close"], window=14
        )
        atr_series = atr_ind.average_true_range()
        atr_value = float(atr_series.iloc[-1])

        # Compute 200-SMA for trend filter (gracefully skip if insufficient data)
        sma_200_value: float | None = None
        if len(candles) >= self.trend_sma_period:
            sma_200_value = float(candles["close"].iloc[-self.trend_sma_period:].mean())

        latest_close = candles["close"].iloc[-1]
        latest_volume = candles["volume"].iloc[-1]
        latest_rsi = rsi_series.iloc[-1]
        latest_bb_upper = bb_upper.iloc[-1]
        latest_bb_middle = bb_middle.iloc[-1]
        latest_bb_lower = bb_lower.iloc[-1]

        volume_avg = candles["volume"].iloc[-self.bb_period :].mean()

        indicators = {
            "bb_upper": float(latest_bb_upper),
            "bb_middle": float(latest_bb_middle),
            "bb_lower": float(latest_bb_lower),
            "rsi": float(latest_rsi),
            "volume": float(latest_volume),
            "volume_avg": float(volume_avg),
            "close": float(latest_close),
            "atr": atr_value,
        }
        if sma_200_value is not None:
            indicators["sma_200"] = sma_200_value

        # Exit logic (if position open)
        if current_position is not None:
            entry_price = current_position.entry_price

            # Take profit: price reverted to mean
            if latest_close <= latest_bb_middle:
                return Signal(
                    action="close_short",
                    confidence=0.8,
                    indicators=indicators,
                    reasoning="take_profit_target: Price reverted to Bollinger middle band.",
                    strategy=self.name,
                )

            # Stop loss (ATR-based or fixed percentage)
            if self.use_atr_stops:
                stop_price = entry_price * (1 + self.atr_multiplier * atr_value / float(latest_close))
            else:
                stop_price = entry_price * (1 + self.stop_loss_pct / 100)
            if latest_close >= stop_price:
                return Signal(
                    action="close_short",
                    confidence=1.0,
                    indicators=indicators,
                    reasoning=f"stop_loss: Price {latest_close:.2f} >= stop {stop_price:.2f}.",
                    strategy=self.name,
                )

            return Signal(
                action="hold",
                confidence=0.5,
                indicators=indicators,
                reasoning="Position open; no exit conditions met.",
                strategy=self.name,
            )

        # Entry logic (no position)

        # Trend filter: skip short entry if price is above 200-SMA
        if self.trend_filter and sma_200_value is not None and float(latest_close) > sma_200_value:
            return Signal(
                action="hold",
                confidence=0.0,
                indicators=indicators,
                reasoning="Trend filter: price above 200-SMA, skipping short.",
                strategy=self.name,
            )

        price_above_bb = latest_close > latest_bb_upper
        volume_elevated = latest_volume > self.volume_multiplier * volume_avg
        rsi_high = latest_rsi > self.rsi_threshold

        if price_above_bb and volume_elevated and rsi_high:
            confidence = min(1.0, (latest_rsi - 65) / 35)
            if self.use_atr_stops:
                stop_loss = float(latest_close) * (1 + self.atr_multiplier * atr_value / float(latest_close))
            else:
                stop_loss = float(latest_close) * (1 + self.stop_loss_pct / 100)
            return Signal(
                action="open_short",
                confidence=confidence,
                indicators=indicators,
                reasoning=(
                    f"Entry: close {latest_close:.2f} > BB upper {latest_bb_upper:.2f}, "
                    f"volume {latest_volume:.2f} > {self.volume_multiplier}x avg {volume_avg:.2f}, "
                    f"RSI {latest_rsi:.1f} > {self.rsi_threshold}."
                ),
                stop_loss=stop_loss,
                take_profit=latest_bb_middle,
                strategy=self.name,
            )

        # Hold with detailed reasoning
        reasons = []
        if not price_above_bb:
            reasons.append(
                f"close {latest_close:.2f} <= BB upper {latest_bb_upper:.2f}"
            )
        if not volume_elevated:
            reasons.append(
                f"volume {latest_volume:.2f} <= {self.volume_multiplier}x avg {volume_avg:.2f}"
            )
        if not rsi_high:
            reasons.append(f"RSI {latest_rsi:.1f} <= threshold {self.rsi_threshold}")

        return Signal(
            action="hold",
            confidence=0.0,
            indicators=indicators,
            reasoning="No entry: " + "; ".join(reasons) + ".",
            strategy=self.name,
        )
