"""Pydantic schemas for decision endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DecisionResponse(BaseModel):
    """Schema for a single decision returned by the API."""

    id: int
    timestamp: datetime
    strategy: str
    pair: str
    action: str
    confidence: float
    indicators: dict[str, float]
    reasoning: str
    ai_analysis: str | None = None
    trade_id: int | None = None


class DecisionListResponse(BaseModel):
    """Paginated list of decisions."""

    total: int
    page: int
    per_page: int
    items: list[DecisionResponse]


class DecisionFilters(BaseModel):
    """Query parameter filters for listing decisions."""

    strategy: str | None = None
    pair: str | None = None
    action: str | None = None
    page: int = 1
    per_page: int = 20
