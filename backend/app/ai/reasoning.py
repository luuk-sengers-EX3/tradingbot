"""Optional AI reasoning module using Anthropic's Claude API."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

import anthropic

if TYPE_CHECKING:
    import pandas as pd
    from app.strategy.base import Signal

logger = logging.getLogger(__name__)
MODEL = "claude-sonnet-4-20250514"


class AIReasoning:
    """Provides supplementary trade analysis via the Anthropic API.

    This module is advisory only — it never blocks or fails trade execution.
    """

    def __init__(self, api_key: str, enabled: bool) -> None:
        self._api_key = api_key
        self._enabled = enabled

    async def analyse_signal(
        self,
        signal: "Signal",
        candles: "pd.DataFrame",
        market_context: dict | None = None,
    ) -> str | None:
        """Analyse a trading signal using Claude. Returns None if disabled or on any error."""
        if not self._enabled or not self._api_key:
            return None
        try:
            recent = candles.tail(5)[
                ["timestamp", "open", "high", "low", "close", "volume"]
            ].to_dict("records")
            prompt = (
                f"Strategy: {signal.strategy}\nPair: {signal.pair}\n"
                f"Proposed action: {signal.action}\nConfidence: {signal.confidence:.2f}\n"
                f"Indicators: {signal.indicators}\nStrategy reasoning: {signal.reasoning}\n"
                f"Recent candles (last 5): {recent}\n\n"
                "Provide a brief analysis (2-3 sentences) of whether this trade makes sense "
                "given the current market context. Be concise and focus on key risks."
            )
            client = anthropic.AsyncAnthropic(api_key=self._api_key)
            response = await asyncio.wait_for(
                client.messages.create(
                    model=MODEL,
                    max_tokens=500,
                    messages=[{"role": "user", "content": prompt}],
                ),
                timeout=10.0,
            )
            return response.content[0].text
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "AI reasoning failed (trading continues unaffected): %s", exc
            )
            return None
