"""Service layer for trade CRUD operations and statistics."""

from __future__ import annotations

import logging
from datetime import date, datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trade import Trade

logger = logging.getLogger(__name__)


async def create_trade(
    db: AsyncSession,
    *,
    pair: str,
    strategy: str,
    entry_price: float,
    quantity: float,
    paper: bool = True,
    direction: str = "short",
    bot_id: int | None = None,
    test_run_id: int | None = None,
    stop_loss_price: float | None = None,
    take_profit_price: float | None = None,
) -> Trade:
    """Open a new trade record in the database."""
    trade = Trade(
        pair=pair,
        strategy=strategy,
        entry_price=entry_price,
        quantity=quantity,
        paper=paper,
        direction=direction,
        bot_id=bot_id,
        test_run_id=test_run_id,
        opened_at=datetime.now(timezone.utc),
        status="open",
        stop_loss_price=stop_loss_price,
        take_profit_price=take_profit_price,
    )
    db.add(trade)
    await db.flush()
    await db.refresh(trade)
    return trade


async def close_trade(
    db: AsyncSession,
    trade_id: int,
    exit_price: float,
    pnl_override: float | None = None,
) -> Trade:
    """Close an existing trade and compute P&L (short: entry - exit).

    If *pnl_override* is provided (e.g. from PaperExecutor with fees),
    it is used instead of the default gross calculation.
    """
    result = await db.execute(select(Trade).where(Trade.id == trade_id))
    trade = result.scalar_one()
    trade.exit_price = exit_price
    trade.closed_at = datetime.now(timezone.utc)
    if pnl_override is not None:
        trade.pnl = pnl_override
    elif trade.direction == "long":
        trade.pnl = (exit_price - trade.entry_price) * trade.quantity
    else:
        trade.pnl = (trade.entry_price - exit_price) * trade.quantity
    trade.status = "closed"
    await db.flush()
    await db.refresh(trade)
    return trade


async def get_trade(db: AsyncSession, trade_id: int) -> Trade | None:
    """Fetch a single trade by ID."""
    result = await db.execute(select(Trade).where(Trade.id == trade_id))
    return result.scalar_one_or_none()


async def list_trades(
    db: AsyncSession,
    *,
    status: str | None = None,
    pair: str | None = None,
    strategy: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[Trade], int]:
    """Return a filtered, paginated list of trades and the total count."""
    query = select(Trade)
    count_query = select(func.count(Trade.id))

    if status:
        query = query.where(Trade.status == status)
        count_query = count_query.where(Trade.status == status)
    if pair:
        query = query.where(Trade.pair == pair)
        count_query = count_query.where(Trade.pair == pair)
    if strategy:
        query = query.where(Trade.strategy == strategy)
        count_query = count_query.where(Trade.strategy == strategy)

    total = (await db.execute(count_query)).scalar() or 0
    query = (
        query.order_by(Trade.id.desc()).offset((page - 1) * per_page).limit(per_page)
    )
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def get_open_trades(db: AsyncSession) -> list[Trade]:
    """Fetch all currently open trades."""
    result = await db.execute(select(Trade).where(Trade.status == "open"))
    return list(result.scalars().all())


async def get_daily_pnl(db: AsyncSession, target_date: date | None = None) -> float:
    """Sum the P&L of all trades closed on the given date (defaults to today)."""
    if target_date is None:
        target_date = datetime.now(timezone.utc).date()
    result = await db.execute(
        select(func.coalesce(func.sum(Trade.pnl), 0.0)).where(
            Trade.status == "closed",
            func.date(Trade.closed_at) == target_date,
        )
    )
    return float(result.scalar() or 0.0)


async def get_trade_stats(db: AsyncSession) -> dict:
    """Compute aggregate trade statistics: win rate, total P&L, count, Sharpe ratio."""
    result = await db.execute(select(Trade).where(Trade.status == "closed"))
    trades = list(result.scalars().all())

    if not trades:
        return {
            "win_rate": 0.0,
            "total_pnl": 0.0,
            "trade_count": 0,
            "sharpe_ratio": 0.0,
        }

    pnls = [t.pnl or 0.0 for t in trades]
    wins = sum(1 for p in pnls if p > 0)
    total_pnl = sum(pnls)
    trade_count = len(trades)
    win_rate = (wins / trade_count) * 100 if trade_count else 0.0

    # Sharpe ratio approximation (mean / std, annualised for daily trades)
    import numpy as np

    pnl_array = np.array(pnls)
    mean_pnl = float(np.mean(pnl_array))
    std_pnl = float(np.std(pnl_array))
    sharpe = (mean_pnl / std_pnl) if std_pnl > 0 else 0.0

    return {
        "win_rate": win_rate,
        "total_pnl": total_pnl,
        "trade_count": trade_count,
        "sharpe_ratio": sharpe,
    }
