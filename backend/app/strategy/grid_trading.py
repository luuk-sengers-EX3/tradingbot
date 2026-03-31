"""Grid trading strategy — profits from range-bound price oscillation."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import pandas as pd
import ta.trend
import ta.volatility

from app.strategy.base import BaseStrategy, Signal

if TYPE_CHECKING:
    from app.models.trade import Trade

logger = logging.getLogger(__name__)


class GridTradingStrategy(BaseStrategy):
    """Places virtual grid levels around a moving average and trades
    when price reaches grid boundaries, profiting from oscillation.

    Uses proximity-based entry: triggers when price is within half a
    grid spacing of a level, rather than requiring exact crossing.
    """

    def __init__(
        self,
        grid_levels: int = 5,
        atr_period: int = 14,
        atr_grid_multiplier: float = 0.5,
        ma_period: int = 50,
        stop_loss_pct: float = 3.0,
        allow_longs: bool = True,
        allow_shorts: bool = True,
    ) -> None:
        self.grid_levels = grid_levels
        self.atr_period = atr_period
        self.atr_grid_multiplier = atr_grid_multiplier
        self.ma_period = ma_period
        self.stop_loss_pct = stop_loss_pct
        self.allow_longs = allow_longs
        self.allow_shorts = allow_shorts

    @property
    def name(self) -> str:
        return "grid_trading"

    async def evaluate(
        self,
        candles: pd.DataFrame,
        current_position: "Trade | None" = None,
    ) -> Signal:
        required = max(self.ma_period, self.atr_period) + 5
        if len(candles) < required:
            return Signal(
                action="hold", confidence=0.0, indicators={},
                reasoning=f"Insufficient data: {len(candles)} candles, need {required}.",
                strategy=self.name,
            )

        close = candles["close"]
        high = candles["high"]
        low = candles["low"]

        ma = ta.trend.SMAIndicator(close=close, window=self.ma_period).sma_indicator()
        atr = ta.volatility.AverageTrueRange(
            high=high, low=low, close=close, window=self.atr_period
        ).average_true_range()

        latest_close = float(close.iloc[-1])
        latest_ma = float(ma.iloc[-1])
        latest_atr = float(atr.iloc[-1])

        grid_spacing = latest_atr * self.atr_grid_multiplier
        if grid_spacing <= 0:
            return Signal(
                action="hold", confidence=0.0,
                indicators={"close": latest_close, "ma": latest_ma, "atr": latest_atr},
                reasoning="Grid spacing is zero (ATR=0).",
                strategy=self.name,
            )

        # Grid levels relative to the MA
        grid_buy_levels = [latest_ma - (i * grid_spacing) for i in range(1, self.grid_levels + 1)]
        grid_sell_levels = [latest_ma + (i * grid_spacing) for i in range(1, self.grid_levels + 1)]

        distance_from_ma = (latest_close - latest_ma) / grid_spacing

        # Proximity threshold: half a grid spacing
        proximity = grid_spacing * 0.5

        indicators = {
            "close": latest_close,
            "ma": latest_ma,
            "atr": latest_atr,
            "grid_spacing": grid_spacing,
            "distance_from_ma": distance_from_ma,
            "nearest_buy_level": grid_buy_levels[0] if grid_buy_levels else 0.0,
            "nearest_sell_level": grid_sell_levels[0] if grid_sell_levels else 0.0,
        }

        # Exit logic
        if current_position is not None:
            entry_price = current_position.entry_price

            if entry_price > latest_close:
                # Short position — take profit at one grid below entry
                tp_price = entry_price - grid_spacing
                if latest_close <= tp_price:
                    return Signal(
                        action="close_short", confidence=0.8, indicators=indicators,
                        reasoning=f"Grid TP: price {latest_close:.2f} <= target {tp_price:.2f} (entry {entry_price:.2f} - spacing {grid_spacing:.2f}).",
                        strategy=self.name,
                    )
                sl_price = entry_price * (1 + self.stop_loss_pct / 100)
                if latest_close >= sl_price:
                    return Signal(
                        action="close_short", confidence=1.0, indicators=indicators,
                        reasoning=f"Grid SL: price {latest_close:.2f} >= stop {sl_price:.2f}.",
                        strategy=self.name,
                    )
            else:
                # Long position — take profit at one grid above entry
                tp_price = entry_price + grid_spacing
                if latest_close >= tp_price:
                    return Signal(
                        action="close_long", confidence=0.8, indicators=indicators,
                        reasoning=f"Grid TP: price {latest_close:.2f} >= target {tp_price:.2f} (entry {entry_price:.2f} + spacing {grid_spacing:.2f}).",
                        strategy=self.name,
                    )
                sl_price = entry_price * (1 - self.stop_loss_pct / 100)
                if latest_close <= sl_price:
                    return Signal(
                        action="close_long", confidence=1.0, indicators=indicators,
                        reasoning=f"Grid SL: price {latest_close:.2f} <= stop {sl_price:.2f}.",
                        strategy=self.name,
                    )

            return Signal(
                action="hold", confidence=0.5, indicators=indicators,
                reasoning=f"Grid position open, {distance_from_ma:.1f} levels from MA.",
                strategy=self.name,
            )

        # Entry logic — proximity-based: is price near a grid level?

        # Check buy levels (price below MA — long entry)
        if self.allow_longs and latest_close < latest_ma:
            for i, level in enumerate(grid_buy_levels):
                if abs(latest_close - level) <= proximity:
                    grid_idx = i + 1
                    confidence = min(1.0, grid_idx / self.grid_levels)
                    return Signal(
                        action="open_long", confidence=confidence, indicators=indicators,
                        reasoning=(
                            f"Grid buy: price {latest_close:.2f} near level {level:.2f} "
                            f"(level {grid_idx}/{self.grid_levels}, {distance_from_ma:.1f} grids below MA)."
                        ),
                        stop_loss=latest_close * (1 - self.stop_loss_pct / 100),
                        take_profit=latest_close + grid_spacing,
                        strategy=self.name,
                    )

        # Check sell levels (price above MA — short entry)
        if self.allow_shorts and latest_close > latest_ma:
            for i, level in enumerate(grid_sell_levels):
                if abs(latest_close - level) <= proximity:
                    grid_idx = i + 1
                    confidence = min(1.0, grid_idx / self.grid_levels)
                    return Signal(
                        action="open_short", confidence=confidence, indicators=indicators,
                        reasoning=(
                            f"Grid sell: price {latest_close:.2f} near level {level:.2f} "
                            f"(level {grid_idx}/{self.grid_levels}, {distance_from_ma:.1f} grids above MA)."
                        ),
                        stop_loss=latest_close * (1 + self.stop_loss_pct / 100),
                        take_profit=latest_close - grid_spacing,
                        strategy=self.name,
                    )

        return Signal(
            action="hold", confidence=0.0, indicators=indicators,
            reasoning=f"No grid level in range. Price {distance_from_ma:.1f} levels from MA, nearest buy {grid_buy_levels[0]:.2f}, nearest sell {grid_sell_levels[0]:.2f}.",
            strategy=self.name,
        )
