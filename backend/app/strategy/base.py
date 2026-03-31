"""Abstract base class and Signal dataclass for all trading strategies."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pandas as pd

if TYPE_CHECKING:
    from app.models.trade import Trade


@dataclass
class Signal:
    """Represents a trading signal produced by a strategy evaluation.

    The candles DataFrame contract: columns must include
    timestamp, open, high, low, close, volume.
    """

    action: str  # "open_short" | "close_short" | "open_long" | "close_long" | "hold"
    confidence: float  # 0.0-1.0
    indicators: dict[str, float]
    reasoning: str
    stop_loss: float | None = None
    take_profit: float | None = None
    strategy: str = ""
    pair: str = ""
    position_size: float | None = None  # Suggested quantity (dynamic sizing)


class BaseStrategy(ABC):
    """Abstract base class that all trading strategies must implement."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable strategy name."""
        ...

    @abstractmethod
    async def evaluate(
        self,
        candles: pd.DataFrame,
        current_position: "Trade | None" = None,
    ) -> Signal:
        """Evaluate the current market state and return a trading signal.

        Args:
            candles: OHLCV DataFrame with columns: timestamp, open, high, low, close, volume.
            current_position: The currently open Trade for this pair/strategy, or None.

        Returns:
            A Signal indicating the recommended action.
        """
        ...
