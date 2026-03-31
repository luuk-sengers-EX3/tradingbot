"""Pydantic schemas for bot control endpoints."""

from __future__ import annotations

from pydantic import BaseModel


class BotStatusResponse(BaseModel):
    """Schema describing the current state of the trading bot."""

    active: bool
    uptime_seconds: float | None = None
    active_pairs: list[str]
    paper_trading: bool
    open_positions: int
