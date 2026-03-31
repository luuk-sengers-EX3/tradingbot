# Futures Support - Architecture Plan

## Trades vs Positions: The Conceptual Gap

Currently the codebase uses `Trade` for everything: an open trade *is* the position, closed by setting `status = "closed"`. This works for spot because a spot buy-sell is a discrete event.

Futures are different:

- **Trade** (or "fill"): A single execution on the exchange. You can have many trades that build up or reduce one position. Example: buy 0.5 BTC, then buy 0.3 BTC more = two trades, one position of 0.8 BTC long.
- **Position**: The net exposure you hold right now. Has an average entry price, current mark price, unrealized PnL, liquidation price, and margin. Positions incur **funding rate** payments every 8 hours.
- **Order**: An intent to trade, which may partially fill across multiple trades.

The current `Trade` model conflates trades and positions. For futures, they must be separated.

## What Already Exists

- `Bot.market_type` field supports `"futures"` as a value
- `BotSettings` has `kraken_futures_api_key` / `kraken_futures_api_secret` fields
- `KrakenFuturesClient` at `app/exchange/kraken_futures_client.py` is functional:
  auth, get_instruments, get_ticker, place_order, get_open_positions, cancel_order
- The client uses the correct Kraken Futures base URL (`futures.kraken.com`) and v3 API

What is **missing**: nothing in `TradingEngine` uses the futures client. No position model exists. No funding rate tracking. No margin/leverage logic in risk management.

## Required Backend Changes

### 1. New `Position` Model (`app/models/position.py`)
Fields: id, bot_id, symbol (PF_XBTUSD), side (long/short), size, avg_entry_price,
mark_price, unrealized_pnl, realized_pnl, liquidation_price, leverage, margin_used,
accumulated_funding, status (open/closed/liquidated), opened_at, closed_at.

### 2. Refactor `Trade` to Track Individual Fills
Add: `market_type` (spot/futures), `position_id` FK (nullable, links fills to position),
`exchange_order_id`. Keep existing fields for spot backward compatibility.

### 3. Position Service (`app/core/position_service.py`)
- `open_position()`: Create position, link first trade/fill
- `add_to_position()`: Average-in, recalculate avg entry
- `reduce_position()`: Partial close, compute realized PnL
- `close_position()`: Full close
- `apply_funding()`: Record 8-hour funding payment
- `sync_from_exchange()`: Poll `KrakenFuturesClient.get_open_positions()` to reconcile

### 4. Trading Engine Changes (`app/core/trading_engine.py`)
- On `start()`: if `bot.market_type == "futures"`, instantiate `KrakenFuturesClient`
  instead of (or alongside) `KrakenClient`
- Use futures symbol mapping: `XBT/USD` -> `PF_XBTUSD`
- Route `_execute_trade()` through futures client for order placement
- Add periodic funding rate sync task in `_run_loop()`

### 5. Risk Manager Changes
- Add leverage-aware position sizing (margin requirement = size / leverage)
- Add liquidation price checking (reject trades too close to liquidation)
- Margin utilization check (reject if available margin < required margin)

### 6. WebSocket for Futures
Kraken Futures uses a different WS endpoint (`wss://futures.kraken.com/ws/v1`).
Either extend `KrakenWebSocket` with a mode switch, or create `KrakenFuturesWS`.

### 7. New API Endpoints
- `GET /positions` - list open futures positions
- `GET /positions/{id}` - single position with fill history
- `POST /positions/{id}/close` - close at market
- `GET /positions/{id}/funding` - funding rate history

## Required Frontend Changes

### 1. Position View (distinct from Trades)
New positions table columns: Symbol, Side, Size, Avg Entry, Mark Price,
Unrealized PnL, Liquidation Price, Margin Used, Funding Cost, Leverage.

### 2. Dashboard Updates
- Show margin utilization bar
- Show funding rate cost/income
- Separate "Positions" (open) from "Trade History" (fills)

### 3. Bot Settings
- Leverage selector (when market_type=futures)
- Futures pair picker (PF_ symbols)
- Margin mode toggle (cross/isolated) - future consideration

### 4. Types
- New `PositionResponse` interface
- Update `TradeResponse` with optional `position_id` and `market_type`

## Migration Path (Incremental)

**Phase 1 - Foundation (no breaking changes)**
1. Add `Position` model + Alembic migration
2. Add `market_type` and `position_id` columns to `Trade` (nullable, defaults to spot)
3. Create `position_service.py` with core CRUD
4. Add `/positions` API endpoints

**Phase 2 - Engine Integration**
5. Branch `_execute_trade()` by market_type: spot path unchanged, futures path new
6. Wire `KrakenFuturesClient` into engine startup based on `bot.market_type`
7. Add futures symbol mapping utility
8. Add funding rate sync background task

**Phase 3 - Risk + Frontend**
9. Extend risk manager with leverage/margin checks
10. Build frontend position view and margin display
11. Add futures WebSocket support

**Phase 4 - Paper Trading**
12. Extend `PaperExecutor` with futures fill simulation (funding, margin)
13. Extend `VirtualPortfolio` to track futures positions with mark-to-market

## Risk Considerations

- **Liquidation**: Futures positions can be liquidated. The bot must monitor liquidation
  price and stop trading well before it. This is the #1 safety concern.
- **Funding rates**: 8-hour payments can erode PnL on long-held positions. Must be
  tracked and visible in the UI.
- **Separate API keys**: Kraken Futures uses completely separate API credentials from
  spot. The settings model already supports this.
- **Symbol mapping**: Spot uses `XBT/USD`, futures uses `PF_XBTUSD`. Must be handled
  correctly throughout the pipeline.
- **Paper trading first**: All futures logic should be testable in paper mode before
  going live. Leverage amplifies losses -- start with low leverage (2-3x).
- **Exchange state as source of truth**: Unlike spot where the DB is primary, futures
  positions should periodically sync from the exchange to catch liquidations, ADL events,
  or manual intervention.
