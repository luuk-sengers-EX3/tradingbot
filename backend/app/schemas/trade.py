"""Pydantic schemas for trade endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, computed_field


class TradeResponse(BaseModel):
    """Schema for a single trade returned by the API."""

    id: int
    pair: str
    strategy: str
    entry_price: float
    exit_price: float | None = None
    quantity: float
    paper: bool = True
    direction: str = "short"
    opened_at: datetime
    closed_at: datetime | None = None
    pnl: float | None = None
    status: str = "open"
    stop_loss_price: float | None = None
    take_profit_price: float | None = None

    model_config = {"from_attributes": True}

    @computed_field  # type: ignore[prop-decorator]
    @property
    def pnl_percentage(self) -> float | None:
        """Calculate profit/loss as a percentage of entry price."""
        if self.pnl is None or self.entry_price == 0:
            return None
        return (self.pnl / (self.entry_price * self.quantity)) * 100


class TradeListResponse(BaseModel):
    """Paginated list of trades."""

    total: int
    page: int
    per_page: int
    items: list[TradeResponse]
