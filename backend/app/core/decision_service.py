"""Service layer for decision logging — all writes are error-safe."""

from __future__ import annotations

import json
import logging
import sys

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.decision import Decision

logger = logging.getLogger(__name__)


async def create_decision(
    db: AsyncSession,
    *,
    strategy: str,
    pair: str,
    action: str,
    confidence: float,
    indicators: dict,
    reasoning: str,
    ai_analysis: str | None = None,
    trade_id: int | None = None,
    bot_id: int | None = None,
    timestamp: "datetime | None" = None,
) -> Decision | None:
    """Persist a new decision record. Returns None on any database error."""
    from datetime import datetime, timezone

    try:
        decision = Decision(
            timestamp=timestamp or datetime.now(timezone.utc),
            strategy=strategy,
            pair=pair,
            action=action,
            confidence=confidence,
            indicators=json.dumps(indicators),
            reasoning=reasoning,
            ai_analysis=ai_analysis,
            trade_id=trade_id,
            bot_id=bot_id,
        )
        db.add(decision)
        await db.flush()
        await db.refresh(decision)
        return decision
    except Exception as exc:
        print(f"[decision_service] create_decision error: {exc}", file=sys.stderr)
        logger.error("Failed to create decision: %s", exc)
        return None


async def update_decision_trade(
    db: AsyncSession,
    decision_id: int,
    trade_id: int,
) -> None:
    """Link a decision to a trade. Silently fails on error."""
    try:
        result = await db.execute(select(Decision).where(Decision.id == decision_id))
        decision = result.scalar_one_or_none()
        if decision:
            decision.trade_id = trade_id
            await db.flush()
    except Exception as exc:
        print(f"[decision_service] update_decision_trade error: {exc}", file=sys.stderr)
        logger.error("Failed to update decision trade link: %s", exc)


async def update_decision_ai_analysis(
    db: AsyncSession,
    decision_id: int,
    ai_analysis: str,
) -> None:
    """Attach AI analysis text to an existing decision. Silently fails on error."""
    try:
        result = await db.execute(select(Decision).where(Decision.id == decision_id))
        decision = result.scalar_one_or_none()
        if decision:
            decision.ai_analysis = ai_analysis
            await db.flush()
    except Exception as exc:
        print(
            f"[decision_service] update_decision_ai_analysis error: {exc}",
            file=sys.stderr,
        )
        logger.error("Failed to update decision AI analysis: %s", exc)


async def delete_all_decisions(db: AsyncSession) -> int:
    """Delete all decision records. Returns count deleted."""
    result = await db.execute(select(func.count(Decision.id)))
    count = result.scalar() or 0
    await db.execute(delete(Decision))
    return count


async def get_decision(db: AsyncSession, decision_id: int) -> Decision | None:
    """Fetch a single decision by ID."""
    result = await db.execute(select(Decision).where(Decision.id == decision_id))
    return result.scalar_one_or_none()


async def list_decisions(
    db: AsyncSession,
    *,
    strategy: str | None = None,
    pair: str | None = None,
    action: str | None = None,
    bot_id: int | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[Decision], int]:
    """Return a filtered, paginated list of decisions and the total count."""
    query = select(Decision)
    count_query = select(func.count(Decision.id))

    if strategy:
        query = query.where(Decision.strategy == strategy)
        count_query = count_query.where(Decision.strategy == strategy)
    if pair:
        query = query.where(Decision.pair == pair)
        count_query = count_query.where(Decision.pair == pair)
    if action:
        query = query.where(Decision.action == action)
        count_query = count_query.where(Decision.action == action)
    if bot_id is not None:
        query = query.where(Decision.bot_id == bot_id)
        count_query = count_query.where(Decision.bot_id == bot_id)

    total = (await db.execute(count_query)).scalar() or 0
    query = (
        query.order_by(Decision.id.desc()).offset((page - 1) * per_page).limit(per_page)
    )
    result = await db.execute(query)
    return list(result.scalars().all()), total
