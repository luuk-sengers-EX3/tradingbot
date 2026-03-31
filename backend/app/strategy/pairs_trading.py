"""Pairs / statistical arbitrage strategy -- trades spread z-score reversion."""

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


class PairsTradingStrategy(BaseStrategy):
    """Statistical arbitrage based on price spread z-score.

    Calculates the z-score of current price relative to a rolling mean.
    When z-score exceeds the entry threshold, opens a mean-reversion trade.
    Exits when z-score reverts toward zero (or hits stop loss).

    This is a single-pair adaptation of pairs trading using the
    Ornstein-Uhlenbeck framework for spread mean reversion.
    """

    def __init__(
        self,
        lookback_period: int = 60,
        entry_z_score: float = 2.0,
        exit_z_score: float = 0.5,
        stop_z_score: float = 3.5,
        atr_period: int = 14,
        atr_stop_multiplier: float = 3.0,
        stop_loss_pct: float = 4.0,
        allow_longs: bool = True,
        allow_shorts: bool = True,
    ) -> None:
        self.lookback_period = lookback_period
        self.entry_z_score = entry_z_score
        self.exit_z_score = exit_z_score
        self.stop_z_score = stop_z_score
        self.atr_period = atr_period
        self.atr_stop_multiplier = atr_stop_multiplier
        self.stop_loss_pct = stop_loss_pct
        self.allow_longs = allow_longs
        self.allow_shorts = allow_shorts

    @property
    def name(self) -> str:
        return "pairs_trading"

    async def evaluate(
        self,
        candles: pd.DataFrame,
        current_position: "Trade | None" = None,
    ) -> Signal:
        required = self.lookback_period + 5
        if len(candles) < required:
            return Signal(
                action="hold",
                confidence=0.0,
                indicators={},
                reasoning=f"Insufficient data: {len(candles)} candles, need {required}.",
                strategy=self.name,
            )

        close = candles["close"]
        high = candles["high"]
        low = candles["low"]

        latest_close = float(close.iloc[-1])

        # Calculate rolling mean and std of close prices
        rolling_mean = float(
            close.rolling(window=self.lookback_period).mean().iloc[-1]
        )
        rolling_std = float(
            close.rolling(window=self.lookback_period).std().iloc[-1]
        )

        if rolling_std == 0 or np.isnan(rolling_std):
            return Signal(
                action="hold",
                confidence=0.0,
                indicators={"close": latest_close, "z_score": 0.0},
                reasoning="Rolling std is zero -- no price variation.",
                strategy=self.name,
            )

        # Z-score: how many standard deviations is price from the mean?
        z_score = (latest_close - rolling_mean) / rolling_std

        # ATR for stops
        atr_ind = ta.volatility.AverageTrueRange(
            high=high, low=low, close=close, window=self.atr_period
        )
        atr_val = float(atr_ind.average_true_range().iloc[-1])

        # Half-life of mean reversion (Ornstein-Uhlenbeck parameter)
        # Estimated from lag-1 autocorrelation of price changes
        price_diff = close.diff().dropna().tail(self.lookback_period)
        if len(price_diff) > 10:
            lag1_corr = float(price_diff.autocorr(lag=1))
            if lag1_corr < 0:
                half_life = (
                    -np.log(2) / np.log(abs(lag1_corr))
                    if abs(lag1_corr) < 1
                    else float("inf")
                )
            else:
                half_life = float("inf")  # Not mean-reverting
        else:
            half_life = float("inf")

        indicators = {
            "close": latest_close,
            "rolling_mean": rolling_mean,
            "rolling_std": rolling_std,
            "z_score": z_score,
            "atr": atr_val,
            "half_life": min(half_life, 999.0),
        }

        # Exit logic
        if current_position is not None:
            entry_price = current_position.entry_price

            # Z-score reverted to exit threshold
            if entry_price > latest_close:
                # Short position -- exit when z-score drops below exit threshold
                if z_score <= self.exit_z_score:
                    return Signal(
                        action="close_short",
                        confidence=0.8,
                        indicators=indicators,
                        reasoning=(
                            f"Spread reverted: z-score {z_score:.2f} "
                            f"<= exit threshold {self.exit_z_score}."
                        ),
                        strategy=self.name,
                    )
                # Stop: z-score went even further out
                if z_score >= self.stop_z_score:
                    return Signal(
                        action="close_short",
                        confidence=1.0,
                        indicators=indicators,
                        reasoning=(
                            f"Z-score stop: {z_score:.2f} "
                            f">= stop threshold {self.stop_z_score}. "
                            f"Spread diverging."
                        ),
                        strategy=self.name,
                    )
                # ATR stop
                atr_stop = entry_price + (atr_val * self.atr_stop_multiplier)
                if latest_close >= atr_stop:
                    return Signal(
                        action="close_short",
                        confidence=1.0,
                        indicators=indicators,
                        reasoning=(
                            f"ATR stop: price {latest_close:.2f} "
                            f">= stop {atr_stop:.2f}."
                        ),
                        strategy=self.name,
                    )
            else:
                # Long position -- exit when z-score rises above neg exit threshold
                if z_score >= -self.exit_z_score:
                    return Signal(
                        action="close_long",
                        confidence=0.8,
                        indicators=indicators,
                        reasoning=(
                            f"Spread reverted: z-score {z_score:.2f} "
                            f">= exit threshold {-self.exit_z_score}."
                        ),
                        strategy=self.name,
                    )
                # Stop: z-score went further negative
                if z_score <= -self.stop_z_score:
                    return Signal(
                        action="close_long",
                        confidence=1.0,
                        indicators=indicators,
                        reasoning=(
                            f"Z-score stop: {z_score:.2f} "
                            f"<= stop threshold {-self.stop_z_score}. "
                            f"Spread diverging."
                        ),
                        strategy=self.name,
                    )
                # ATR stop
                atr_stop = entry_price - (atr_val * self.atr_stop_multiplier)
                if latest_close <= atr_stop:
                    return Signal(
                        action="close_long",
                        confidence=1.0,
                        indicators=indicators,
                        reasoning=(
                            f"ATR stop: price {latest_close:.2f} "
                            f"<= stop {atr_stop:.2f}."
                        ),
                        strategy=self.name,
                    )

            return Signal(
                action="hold",
                confidence=0.5,
                indicators=indicators,
                reasoning=(
                    f"Spread position open. Z-score: {z_score:.2f}, "
                    f"half-life: {half_life:.1f}."
                ),
                strategy=self.name,
            )

        # Entry logic -- only enter if half-life suggests mean reversion
        mean_reverting = half_life < self.lookback_period

        # Price far above mean -> short (expect reversion down)
        if z_score >= self.entry_z_score and self.allow_shorts and mean_reverting:
            confidence = min(1.0, abs(z_score) / self.stop_z_score)
            stop_loss = latest_close + (atr_val * self.atr_stop_multiplier)
            return Signal(
                action="open_short",
                confidence=confidence,
                indicators=indicators,
                reasoning=(
                    f"Spread overextended high: z-score {z_score:.2f} "
                    f">= {self.entry_z_score}. "
                    f"Half-life: {half_life:.1f} candles. Expecting reversion."
                ),
                stop_loss=stop_loss,
                take_profit=rolling_mean,
                strategy=self.name,
            )

        # Price far below mean -> long (expect reversion up)
        if z_score <= -self.entry_z_score and self.allow_longs and mean_reverting:
            confidence = min(1.0, abs(z_score) / self.stop_z_score)
            stop_loss = latest_close - (atr_val * self.atr_stop_multiplier)
            return Signal(
                action="open_long",
                confidence=confidence,
                indicators=indicators,
                reasoning=(
                    f"Spread overextended low: z-score {z_score:.2f} "
                    f"<= {-self.entry_z_score}. "
                    f"Half-life: {half_life:.1f} candles. Expecting reversion."
                ),
                stop_loss=stop_loss,
                take_profit=rolling_mean,
                strategy=self.name,
            )

        reasons = []
        if abs(z_score) < self.entry_z_score:
            reasons.append(
                f"z-score {z_score:.2f} within +/-{self.entry_z_score} band"
            )
        if not mean_reverting:
            reasons.append(
                f"half-life {half_life:.1f} > lookback {self.lookback_period} "
                f"(not mean-reverting)"
            )

        return Signal(
            action="hold",
            confidence=0.0,
            indicators=indicators,
            reasoning=(
                "No entry: " + "; ".join(reasons) + "."
                if reasons
                else "No entry conditions."
            ),
            strategy=self.name,
        )
