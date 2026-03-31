"""Volatility-based regime detection for strategy switching."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class VolatilityRegimeDetector:
    """Classifies market regime based on rolling volatility z-score.

    Regimes:
        - "mean_reversion": Low volatility, price likely to range
        - "trending": High volatility, price likely to trend
        - "ambiguous": Transitional, reduce position size or stay flat
    """

    def __init__(
        self,
        vol_window: int = 20,
        vol_lookback: int = 100,
        low_threshold: float = -0.5,
        high_threshold: float = 1.0,
    ) -> None:
        self.vol_window = vol_window
        self.vol_lookback = vol_lookback
        self.low_threshold = low_threshold
        self.high_threshold = high_threshold

    def detect(self, candles: pd.DataFrame) -> str:
        """Detect the current market regime from candle data.

        Args:
            candles: OHLCV DataFrame with at least vol_lookback + vol_window rows.

        Returns:
            One of: "mean_reversion", "trending", "ambiguous"
        """
        required = self.vol_lookback + self.vol_window
        if len(candles) < required:
            return "ambiguous"

        returns = candles["close"].pct_change().dropna()
        rolling_vol = returns.rolling(window=self.vol_window).std()
        rolling_vol_mean = rolling_vol.rolling(window=self.vol_lookback).mean()
        rolling_vol_std = rolling_vol.rolling(window=self.vol_lookback).std()

        current_vol = rolling_vol.iloc[-1]
        mean_vol = rolling_vol_mean.iloc[-1]
        std_vol = rolling_vol_std.iloc[-1]

        if std_vol == 0 or np.isnan(std_vol):
            return "ambiguous"

        z_score = (current_vol - mean_vol) / std_vol

        if z_score < self.low_threshold:
            return "mean_reversion"
        elif z_score > self.high_threshold:
            return "trending"
        return "ambiguous"

    def get_sizing_multiplier(self, regime: str) -> float:
        """Return a position sizing multiplier for the regime.

        - mean_reversion: 1.0 (full size)
        - trending: 1.0 (full size)
        - ambiguous: 0.5 (reduced size)
        """
        if regime == "ambiguous":
            return 0.5
        return 1.0
