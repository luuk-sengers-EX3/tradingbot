"""Decisions API routes — list and retrieve decision records."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import decision_service
from app.database import get_db
from app.schemas.common import ApiResponse, success_response
from app.schemas.decision import DecisionListResponse, DecisionResponse

router = APIRouter(prefix="/decisions", tags=["decisions"])


def _decision_to_response(d: object) -> DecisionResponse:
    """Convert a Decision ORM object to a response schema, deserialising indicators."""
    indicators = {}
    if d.indicators:
        try:
            indicators = json.loads(d.indicators)
        except (json.JSONDecodeError, TypeError):
            indicators = {}
    return DecisionResponse(
        id=d.id,
        timestamp=d.timestamp,
        strategy=d.strategy,
        pair=d.pair,
        action=d.action,
        confidence=d.confidence,
        indicators=indicators,
        reasoning=d.reasoning,
        ai_analysis=d.ai_analysis,
        trade_id=d.trade_id,
    )


@router.get("", response_model=ApiResponse[DecisionListResponse])
async def list_decisions_endpoint(
    strategy: str | None = None,
    pair: str | None = None,
    action: str | None = None,
    bot_id: int | None = None,
    page: int = 1,
    per_page: int = 20,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[DecisionListResponse]:
    """Return a paginated list of decisions, optionally filtered."""
    decisions, total = await decision_service.list_decisions(
        db, strategy=strategy, pair=pair, action=action, bot_id=bot_id, page=page, per_page=per_page
    )
    items = [_decision_to_response(d) for d in decisions]
    return success_response(
        DecisionListResponse(total=total, page=page, per_page=per_page, items=items)
    )


@router.delete("", response_model=ApiResponse)
async def clear_decisions(db: AsyncSession = Depends(get_db)) -> ApiResponse:
    """Delete all decision records."""
    count = await decision_service.delete_all_decisions(db)
    return success_response({"deleted": count})


@router.get("/{decision_id}", response_model=ApiResponse[DecisionResponse])
async def get_decision_endpoint(
    decision_id: int,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[DecisionResponse]:
    """Return a single decision by ID with deserialised indicators."""
    decision = await decision_service.get_decision(db, decision_id)
    if decision is None:
        raise HTTPException(status_code=404, detail="Decision not found.")
    return success_response(_decision_to_response(decision))
