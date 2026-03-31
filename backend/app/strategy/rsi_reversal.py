"""RSI reversal short-selling strategy — enters when RSI peaks and begins declining."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import TYPE_CHECKING

import pandas as pd
import ta.momentum
import ta.volatility

from app.strategy.base import BaseStrategy, Signal

if TYPE_CHECKING:
    from app.models.trade import Trade

logger = logging.getLogger(__name__)


class RSIReversalStrategy(BaseStrategy):
    """Opens short positions when RSI crosses above the overbought threshold
    and then begins to decline, indicating potential price reversal."""

    def __init__(
        self,
        rsi_period: int = 14,
        rsi_overbought: float = 70.0,
        rsi_neutral: float = 50.0,
        stop_loss_pct: float = 2.0,
        max_hold_hours: float = 24.0,
        min_price_movement_pct: float = 1.0,
        use_atr_stops: bool = True,
        atr_multiplier: float = 2.0,
        atr_period: int = 14,
    ) -> None:
        self.rsi_period = rsi_period
        self.rsi_overbought = rsi_overbought
        self.rsi_neutral = rsi_neutral
        self.stop_loss_pct = stop_loss_pct
        self.max_hold_hours = max_hold_hours
        self.min_price_movement_pct = min_price_movement_pct
        self.use_atr_stops = use_atr_stops
        self.atr_multiplier = atr_multiplier
        self.atr_period = atr_period

    @property
    def name(self) -> str:
        """Human-readable strategy name."""
        return "rsi_reversal"

    async def evaluate(
        self,
        candles: pd.DataFrame,
        current_position: "Trade | None" = None,
    ) -> Signal:
        """Evaluate the current market for an RSI-reversal short opportunity."""
        required = self.rsi_period + 2
        if len(candles) < required:
            return Signal(
                action="hold",
                confidence=0.0,
                indicators={},
                reasoning=f"Insufficient data: {len(candles)} candles, need {required}.",
                strategy=self.name,
            )

        rsi_indicator = ta.momentum.RSIIndicator(
            close=candles["close"], window=self.rsi_period
        )
        rsi_series = rsi_indicator.rsi()

        # Compute ATR for dynamic stops
        atr_ind = ta.volatility.AverageTrueRange(
            high=candles["high"], low=candles["low"], close=candles["close"],
            window=self.atr_period,
        )
        atr_series = atr_ind.average_true_range()
        atr_value = float(atr_series.iloc[-1])

        current_rsi = rsi_series.iloc[-1]
        prev_rsi = rsi_series.iloc[-2]
        latest_close = float(candles["close"].iloc[-1])

        indicators: dict[str, float] = {
            "rsi": float(current_rsi),
            "rsi_previous": float(prev_rsi),
            "close": latest_close,
            "atr": atr_value,
        }

        # Exit logic (position open)
        if current_position is not None:
            entry_price = current_position.entry_price
            opened_at = current_position.opened_at
            now = datetime.now(timezone.utc)
            # Ensure opened_at is timezone-aware for comparison
            if opened_at.tzinfo is None:
                opened_at = opened_at.replace(tzinfo=timezone.utc)
            hold_hours = (now - opened_at).total_seconds() / 3600

            indicators["entry_price"] = entry_price
            indicators["hold_hours"] = hold_hours

            # RSI neutral exit
            if current_rsi < self.rsi_neutral:
                return Signal(
                    action="close_short",
                    confidence=0.8,
                    indicators=indicators,
                    reasoning=f"rsi_neutral: RSI {current_rsi:.1f} fell below neutral {self.rsi_neutral}.",
                    strategy=self.name,
                )

            # Time-based exit
            price_change_pct = abs((latest_close - entry_price) / entry_price) * 100
            if (
                hold_hours > self.max_hold_hours
                and price_change_pct < self.min_price_movement_pct
            ):
                return Signal(
                    action="close_short",
                    confidence=0.6,
                    indicators=indicators,
                    reasoning=(
                        f"time_exit: Held {hold_hours:.1f}h (>{self.max_hold_hours}h) "
                        f"with only {price_change_pct:.2f}% movement."
                    ),
                    strategy=self.name,
                )

            # Stop loss (ATR-based or fixed percentage)
            if self.use_atr_stops:
                stop_price = entry_price * (1 + self.atr_multiplier * atr_value / latest_close)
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
        if prev_rsi > self.rsi_overbought and current_rsi < prev_rsi:
            confidence = min(1.0, (prev_rsi - self.rsi_overbought) / 30)
            if self.use_atr_stops:
                stop_loss = latest_close * (1 + self.atr_multiplier * atr_value / latest_close)
            else:
                stop_loss = latest_close * (1 + self.stop_loss_pct / 100)
            return Signal(
                action="open_short",
                confidence=confidence,
                indicators=indicators,
                reasoning=(
                    f"Entry: RSI peaked at {prev_rsi:.1f} (>{self.rsi_overbought}) "
                    f"and declined to {current_rsi:.1f}."
                ),
                stop_loss=stop_loss,
                strategy=self.name,
            )

        # Hold
        reasons = []
        if prev_rsi <= self.rsi_overbought:
            reasons.append(
                f"previous RSI {prev_rsi:.1f} <= overbought {self.rsi_overbought}"
            )
        if current_rsi >= prev_rsi:
            reasons.append(f"RSI still rising ({prev_rsi:.1f} -> {current_rsi:.1f})")

        return Signal(
            action="hold",
            confidence=0.0,
            indicators=indicators,
            reasoning="No entry: " + "; ".join(reasons) + "."
            if reasons
            else "No entry conditions met.",
            strategy=self.name,
        )
