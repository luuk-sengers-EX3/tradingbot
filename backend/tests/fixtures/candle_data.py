"""Test fixture helpers for generating reproducible OHLCV candle DataFrames."""

from __future__ import annotations

import numpy as np
import pandas as pd


def make_candles(
    n: int,
    base_price: float = 100.0,
    trend: float = 0.0,
    volatility: float = 1.0,
) -> pd.DataFrame:
    """Generate *n* synthetic OHLCV candles.

    Args:
        n: Number of candles.
        base_price: Starting close price.
        trend: Per-candle linear drift added to the close.
        volatility: Standard deviation of random price noise.

    Returns:
        DataFrame with columns: timestamp, open, high, low, close, volume.
    """
    np.random.seed(42)
    closes = base_price + np.cumsum(np.random.normal(trend, volatility, n))
    opens = np.roll(closes, 1)
    opens[0] = base_price
    highs = np.maximum(opens, closes) + np.abs(np.random.normal(0, volatility * 0.5, n))
    lows = np.minimum(opens, closes) - np.abs(np.random.normal(0, volatility * 0.5, n))
    volumes = np.abs(np.random.normal(1000, 200, n))
    timestamps = np.arange(n, dtype=float)

    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )


def make_bb_breakout_candles() -> pd.DataFrame:
    """Create 30 candles where the last candle breaks above the upper Bollinger Band
    with high volume and elevated RSI (>65)."""
    np.random.seed(42)
    n = 30
    # Stable prices for the first 29 candles around 100
    closes = 100.0 + np.random.normal(0, 0.5, n)
    # Make the last candle spike well above the mean (>3 std devs)
    mean_val = np.mean(closes[:29])
    std_val = np.std(closes[:29])
    closes[-1] = mean_val + 3.5 * std_val

    # Create a rising pattern in the last few candles to push RSI > 65
    for i in range(n - 8, n - 1):
        closes[i] = closes[i - 1] + 0.8

    # Final spike
    closes[-1] = mean_val + 3.5 * std_val

    opens = np.roll(closes, 1)
    opens[0] = 100.0
    highs = np.maximum(opens, closes) + np.abs(np.random.normal(0, 0.3, n))
    lows = np.minimum(opens, closes) - np.abs(np.random.normal(0, 0.3, n))

    # Normal volume for first candles, spike volume on last
    volumes = np.abs(np.random.normal(1000, 100, n))
    volumes[-1] = np.mean(volumes[:29]) * 3.5

    return pd.DataFrame(
        {
            "timestamp": np.arange(n, dtype=float),
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )


def make_bb_no_signal_candles() -> pd.DataFrame:
    """Create 30 candles with normal price action and low volume — no entry signal."""
    np.random.seed(42)
    n = 30
    closes = 100.0 + np.random.normal(0, 0.3, n)
    opens = np.roll(closes, 1)
    opens[0] = 100.0
    highs = np.maximum(opens, closes) + 0.1
    lows = np.minimum(opens, closes) - 0.1
    volumes = np.abs(np.random.normal(500, 50, n))  # Low volume

    return pd.DataFrame(
        {
            "timestamp": np.arange(n, dtype=float),
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )


def make_rsi_reversal_candles() -> pd.DataFrame:
    """Create 20 candles where RSI peaks above 70 on the second-to-last candle
    and declines on the last candle (entry signal for RSI reversal)."""
    np.random.seed(42)
    n = 20
    # Strong uptrend to push RSI above 70, then slight decline at the end
    closes = np.zeros(n)
    closes[0] = 100.0
    for i in range(1, n - 1):
        closes[i] = closes[i - 1] + np.random.uniform(0.5, 1.5)
    # Last candle declines slightly
    closes[-1] = closes[-2] - 0.5

    opens = np.roll(closes, 1)
    opens[0] = 100.0
    highs = np.maximum(opens, closes) + np.abs(np.random.normal(0, 0.3, n))
    lows = np.minimum(opens, closes) - np.abs(np.random.normal(0, 0.3, n))
    volumes = np.abs(np.random.normal(1000, 100, n))

    return pd.DataFrame(
        {
            "timestamp": np.arange(n, dtype=float),
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )


def make_rsi_still_rising_candles() -> pd.DataFrame:
    """Create 20 candles with prices consistently rising — RSI stays high
    and never dips, so no reversal entry should trigger."""
    np.random.seed(42)
    n = 20
    closes = np.zeros(n)
    closes[0] = 100.0
    for i in range(1, n):
        closes[i] = closes[i - 1] + np.random.uniform(0.5, 1.5)

    opens = np.roll(closes, 1)
    opens[0] = 100.0
    highs = np.maximum(opens, closes) + np.abs(np.random.normal(0, 0.3, n))
    lows = np.minimum(opens, closes) - np.abs(np.random.normal(0, 0.3, n))
    volumes = np.abs(np.random.normal(1000, 100, n))

    return pd.DataFrame(
        {
            "timestamp": np.arange(n, dtype=float),
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )


def make_insufficient_candles(n: int) -> pd.DataFrame:
    """Create a small DataFrame with only *n* candles (for guard clause tests)."""
    np.random.seed(42)
    closes = 100.0 + np.random.normal(0, 1.0, n)
    opens = np.roll(closes, 1)
    opens[0] = 100.0
    highs = np.maximum(opens, closes) + 0.5
    lows = np.minimum(opens, closes) - 0.5
    volumes = np.abs(np.random.normal(1000, 100, n))

    return pd.DataFrame(
        {
            "timestamp": np.arange(n, dtype=float),
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )
