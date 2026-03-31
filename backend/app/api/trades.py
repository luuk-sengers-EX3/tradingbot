"""Trades API routes — list and retrieve trade records."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import trade_service
from app.database import get_db
from app.models.trade import Trade
from app.schemas.common import ApiResponse, success_response
from app.schemas.trade import TradeListResponse, TradeResponse

router = APIRouter(prefix="/trades", tags=["trades"])


@router.get("", response_model=ApiResponse[TradeListResponse])
async def list_trades_endpoint(
    status: str | None = None,
    pair: str | None = None,
    strategy: str | None = None,
    page: int = 1,
    per_page: int = 20,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[TradeListResponse]:
    """Return a paginated list of trades, optionally filtered."""
    trades, total = await trade_service.list_trades(
        db, status=status, pair=pair, strategy=strategy, page=page, per_page=per_page
    )
    items = [
        TradeResponse(
            id=t.id,
            pair=t.pair,
            strategy=t.strategy,
            direction=t.direction,
            entry_price=t.entry_price,
            exit_price=t.exit_price,
            quantity=t.quantity,
            paper=t.paper,
            opened_at=t.opened_at,
            closed_at=t.closed_at,
            pnl=t.pnl,
            status=t.status,
            stop_loss_price=t.stop_loss_price,
            take_profit_price=t.take_profit_price,
        )
        for t in trades
    ]
    return success_response(
        TradeListResponse(total=total, page=page, per_page=per_page, items=items)
    )


@router.get("/{trade_id}", response_model=ApiResponse[TradeResponse])
async def get_trade_endpoint(
    trade_id: int,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[TradeResponse]:
    """Return a single trade by ID."""
    trade = await trade_service.get_trade(db, trade_id)
    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found.")
    return success_response(
        TradeResponse(
            id=trade.id,
            pair=trade.pair,
            strategy=trade.strategy,
            direction=trade.direction,
            entry_price=trade.entry_price,
            exit_price=trade.exit_price,
            quantity=trade.quantity,
            paper=trade.paper,
            opened_at=trade.opened_at,
            closed_at=trade.closed_at,
            pnl=trade.pnl,
            status=trade.status,
            stop_loss_price=trade.stop_loss_price,
            take_profit_price=trade.take_profit_price,
        )
    )


@router.post("/recalculate-pnl", response_model=ApiResponse)
async def recalculate_pnl(
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Recalculate P&L for all closed trades that have pnl=0 but entry != exit price.

    Fixes historical data from the VirtualPortfolio bug that stored 0.0 as pnl_override.
    """
    from sqlalchemy import and_

    result = await db.execute(
        select(Trade).where(
            and_(
                Trade.status == "closed",
                Trade.exit_price.isnot(None),
                Trade.pnl == 0.0,
                Trade.entry_price != Trade.exit_price,
            )
        )
    )
    trades = list(result.scalars().all())
    fixed = 0
    for t in trades:
        if t.direction == "long":
            t.pnl = (t.exit_price - t.entry_price) * t.quantity
        else:
            t.pnl = (t.entry_price - t.exit_price) * t.quantity
        fixed += 1
    await db.flush()
    return success_response({"recalculated": fixed})


@router.post("/{trade_id}/close", response_model=ApiResponse)
async def close_trade_manually(
    trade_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ApiResponse:
    """Manually close an open trade at current market price."""
    from app.exchange.kraken_client import KrakenClient

    trade = await trade_service.get_trade(db, trade_id)
    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found.")
    if trade.status != "open":
        raise HTTPException(status_code=400, detail="Trade is not open.")

    # Try to reuse the engine's client; fall back to a keyless one.
    engine = request.app.state.trading_engine
    shared_client = getattr(engine, "_kraken_client", None)
    client = shared_client if shared_client is not None else KrakenClient()
    own_client = shared_client is None

    current_price = 0.0
    try:
        ticker = await client.get_ticker(trade.pair)
        # Kraken returns {pair_key: {c: [last_price, ...], ...}}
        for pair_data in ticker.values():
            if isinstance(pair_data, dict):
                c = pair_data.get("c", [])
                if c:
                    current_price = float(c[0])
                break
    except Exception:
        current_price = 0.0
    finally:
        if own_client:
            await client.close()

    if current_price <= 0:
        raise HTTPException(status_code=503, detail="Could not fetch current price.")

    closed = await trade_service.close_trade(db, trade_id, exit_price=current_price)
    return success_response(
        {
            "id": closed.id,
            "pair": closed.pair,
            "exit_price": closed.exit_price,
            "pnl": closed.pnl,
            "status": closed.status,
        }
    )
