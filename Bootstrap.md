# Bootstrap: Kraken Crypto Short Trading Bot

## Project Overview

Build a full-stack application for automated cryptocurrency short trading on Kraken, implementing **Mean Reversion (Bollinger Bands)** and **RSI Reversal** strategies. The system includes a real-time web dashboard for monitoring, trade management, and configuration.

**Name:** `kraken-short-bot`
**Primary Language:** Python (backend) + React/TypeScript (frontend)

---

## Architecture

### High-Level Components

```
┌─────────────────────────────────────────────────────┐
│                  React Dashboard (Vite + TS)         │
│  ┌──────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐  │
│  │ Trade    │ │ Trade    │ │ Live   │ │ Settings │  │
│  │ Dashboard│ │ Reasoning│ │ Market │ │ & Config │  │
│  └──────────┘ └──────────┘ └────────┘ └──────────┘  │
│          ▲           ▲          ▲          │          │
│          │     WebSocket + REST API       │          │
└──────────┼───────────┼──────────┼─────────┼──────────┘
           │           │          │         ▼
┌──────────┴───────────┴──────────┴─────────┴──────────┐
│              FastAPI Backend                          │
│  ┌──────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐  │
│  │ Trading  │ │ Decision │ │ Market │ │ Config   │  │
│  │ Engine   │ │ Logger   │ │ Feed   │ │ Manager  │  │
│  └────┬─────┘ └──────────┘ └───┬────┘ └──────────┘  │
│       │                        │                     │
│  ┌────┴────────────────────────┴────┐                │
│  │     Strategy Engine              │                │
│  │  ┌────────────┐ ┌─────────────┐  │                │
│  │  │ Mean       │ │ RSI         │  │                │
│  │  │ Reversion  │ │ Reversal    │  │                │
│  │  └────────────┘ └─────────────┘  │                │
│  └──────────────────────────────────┘                │
│       │                        │                     │
│  ┌────┴────┐              ┌───┴────┐                 │
│  │ Kraken  │              │ LLM    │                 │
│  │ API     │              │ Layer  │                 │
│  │ Client  │              │(optional)               │
│  └─────────┘              └────────┘                 │
└──────────────────────────────────────────────────────┘
           │
     ┌─────┴─────┐
     │  SQLite    │
     │  Database  │
     └───────────┘
```

### Tech Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| Backend API | **FastAPI** | Async-native, WebSocket support, auto-generated OpenAPI docs |
| Trading Engine | **Python + asyncio** | Async event loop for concurrent market monitoring and trade execution |
| Market Data | **Kraken WebSocket API** | Real-time price feeds, no polling needed |
| Trade Execution | **Kraken REST API** | Order placement, position management |
| Strategy Calc | **pandas + numpy + ta-lib** | Technical indicators (Bollinger Bands, RSI, VWAP) |
| LLM Integration | **Anthropic SDK (Claude)** | Optional AI-powered trade reasoning and market analysis |
| Database | **SQLite + SQLAlchemy** | Lightweight, zero-config, sufficient for trade logging |
| Frontend | **React + TypeScript + Vite** | Fast dev server, type safety |
| UI Components | **shadcn/ui + Tailwind CSS** | Clean, professional component library |
| Charts | **Recharts or Lightweight Charts (TradingView)** | Real-time capable, financial chart support |
| Real-time Comms | **WebSocket (native)** | Backend pushes live data to dashboard |

---

## Directory Structure

```
kraken-short-bot/
├── bootstrap.md
├── README.md
├── docker-compose.yml              # Optional: for containerised deployment
│
├── backend/
│   ├── pyproject.toml
│   ├── .env.example                # Template for secrets
│   ├── alembic/                    # DB migrations
│   │   └── versions/
│   │
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app entry point
│   │   ├── config.py               # Settings management (pydantic-settings)
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes/
│   │   │   │   ├── trades.py       # GET /trades, GET /trades/{id}
│   │   │   │   ├── bot.py          # POST /bot/start, POST /bot/stop, GET /bot/status
│   │   │   │   ├── market.py       # GET /market/ticker, WebSocket /ws/market
│   │   │   │   ├── decisions.py    # GET /decisions (trade reasoning log)
│   │   │   │   └── settings.py     # GET/PUT /settings
│   │   │   └── websocket.py        # WebSocket manager for dashboard push
│   │   │
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── kraken_client.py    # Kraken REST API wrapper (auth, signing, orders)
│   │   │   ├── kraken_ws.py        # Kraken WebSocket client (market data stream)
│   │   │   ├── trading_engine.py   # Main engine: orchestrates strategies, risk, execution
│   │   │   └── risk_manager.py     # Position sizing, stop-loss, max drawdown enforcement
│   │   │
│   │   ├── strategies/
│   │   │   ├── __init__.py
│   │   │   ├── base.py             # Abstract base strategy class
│   │   │   ├── mean_reversion.py   # Bollinger Band mean reversion strategy
│   │   │   └── rsi_reversal.py     # RSI overbought/oversold reversal strategy
│   │   │
│   │   ├── ai/
│   │   │   ├── __init__.py
│   │   │   └── reasoning.py        # LLM-powered trade analysis and reasoning
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── database.py         # SQLAlchemy engine, session
│   │   │   ├── trade.py            # Trade ORM model
│   │   │   ├── decision.py         # Decision/reasoning log ORM model
│   │   │   └── settings.py         # Persisted settings ORM model
│   │   │
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── trade_service.py    # Trade CRUD, performance calculations
│   │       └── decision_service.py # Decision logging and retrieval
│   │
│   └── tests/
│       ├── test_strategies/
│       ├── test_kraken_client/
│       └── test_risk_manager/
│
└── frontend/
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    ├── tailwind.config.ts
    │
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── api/
        │   ├── client.ts            # Axios/fetch wrapper for backend API
        │   └── websocket.ts         # WebSocket hook for real-time data
        │
        ├── pages/
        │   ├── Dashboard.tsx         # Trade overview, P&L charts, active positions
        │   ├── TradeReasoning.tsx     # Decision log with filter/search
        │   ├── MarketFeed.tsx         # Live candlestick chart + order book
        │   └── Settings.tsx           # API keys, LLM config, risk parameters
        │
        ├── components/
        │   ├── layout/
        │   │   ├── Sidebar.tsx
        │   │   └── Header.tsx        # Bot status indicator + start/stop button
        │   ├── trades/
        │   │   ├── TradeTable.tsx
        │   │   ├── TradeCard.tsx
        │   │   └── PnLChart.tsx
        │   ├── market/
        │   │   ├── CandlestickChart.tsx
        │   │   ├── OrderBook.tsx
        │   │   └── TickerBar.tsx
        │   ├── reasoning/
        │   │   ├── DecisionCard.tsx
        │   │   └── DecisionTimeline.tsx
        │   └── settings/
        │       ├── ApiKeyForm.tsx
        │       ├── RiskSettings.tsx
        │       └── LlmSettings.tsx
        │
        ├── hooks/
        │   ├── useWebSocket.ts
        │   ├── useBotStatus.ts
        │   └── useTrades.ts
        │
        └── types/
            └── index.ts              # Shared TypeScript interfaces
```

---

## Core Data Models

### Trade

```python
class Trade(Base):
    __tablename__ = "trades"

    id: str                    # UUID
    strategy: str              # "mean_reversion" | "rsi_reversal"
    pair: str                  # e.g. "XBT/USD"
    direction: str             # "short" | "long"
    entry_price: float
    exit_price: float | None
    volume: float
    leverage: str              # e.g. "3:1"
    status: str                # "open" | "closed" | "cancelled"
    pnl: float | None          # Realised P&L
    pnl_pct: float | None      # P&L as percentage
    stop_loss: float | None
    take_profit: float | None
    entry_time: datetime
    exit_time: datetime | None
    kraken_order_id: str
    decision_id: str           # FK to decision log
    created_at: datetime
    updated_at: datetime
```

### Decision (Trade Reasoning Log)

```python
class Decision(Base):
    __tablename__ = "decisions"

    id: str                    # UUID
    timestamp: datetime
    strategy: str              # Which strategy triggered
    pair: str
    action: str                # "open_short" | "close_short" | "hold" | "rejected"
    reasoning: str             # Human-readable explanation of why
    indicators: dict           # JSON: {"rsi": 78.2, "bb_upper": 67500, "price": 68100, ...}
    market_context: dict       # JSON: {"trend": "bullish", "volume_24h": ..., "funding_rate": ...}
    ai_analysis: str | None    # Optional LLM-generated deeper analysis
    confidence: float          # 0.0 - 1.0 confidence score
    risk_check_passed: bool    # Did it pass risk management filters?
    risk_check_details: str    # Why it passed or was rejected
    trade_id: str | None       # FK to trade if action was taken
```

### Settings (Persisted Configuration)

```python
class Settings(Base):
    __tablename__ = "settings"

    id: int                    # Always 1 (singleton)

    # Kraken API
    kraken_api_key: str        # Encrypted at rest
    kraken_api_secret: str     # Encrypted at rest

    # LLM Configuration
    llm_provider: str          # "anthropic" | "none"
    llm_model: str             # e.g. "claude-sonnet-4-20250514"
    llm_api_key: str           # Encrypted at rest
    use_ai_reasoning: bool     # Enable/disable AI analysis on each decision

    # Risk Management
    max_position_pct: float    # Max % of account per trade (default: 2.0)
    max_open_positions: int    # Max simultaneous positions (default: 3)
    default_leverage: str      # e.g. "3:1"
    stop_loss_pct: float       # Default stop-loss % from entry (default: 3.0)
    take_profit_pct: float     # Default take-profit % from entry (default: 5.0)
    max_daily_loss_pct: float  # Kill switch: max daily drawdown % (default: 5.0)
    trailing_stop: bool        # Enable trailing stop-loss (default: false)

    # Strategy Parameters
    mr_bb_period: int          # Bollinger Band period (default: 20)
    mr_bb_std: float           # Bollinger Band std deviations (default: 2.0)
    mr_timeframe: str          # Candle timeframe: "1h" | "4h" | "15m"
    rsi_period: int            # RSI lookback period (default: 14)
    rsi_overbought: float      # RSI short trigger (default: 70.0)
    rsi_oversold: float        # RSI close trigger (default: 30.0)
    rsi_timeframe: str         # Candle timeframe for RSI

    # Trading Pairs
    active_pairs: list[str]    # e.g. ["XBT/USD", "ETH/USD"]

    # Bot State
    bot_active: bool           # Is the bot currently running
```

---

## Strategy Specifications

### Strategy 1: Mean Reversion (Bollinger Bands)

**Entry Signal (Short):**
1. Calculate 20-period SMA and Bollinger Bands (2 std dev) on configured timeframe
2. Price closes above the upper Bollinger Band
3. Confirm with volume: current volume > 1.5x average volume (avoid low-conviction signals)
4. RSI > 65 as secondary confirmation (avoid shorting in strong trends without momentum)

**Exit Signal:**
- **Take Profit:** Price returns to SMA (middle band)
- **Stop Loss:** Price moves X% above entry (configurable, default 3%)
- **Trailing Stop:** Optional — lock in profits as price reverts

**Decision Logging:**
On every candle close, log: current price, BB upper/middle/lower, volume ratio, RSI value, and a plain-English explanation of why the signal was triggered or rejected.

### Strategy 2: RSI Reversal

**Entry Signal (Short):**
1. RSI (14-period) crosses above 70 (overbought territory)
2. Wait for RSI to start declining (confirmation of reversal, not just touching 70)
3. Optional: confirm with bearish candlestick pattern or negative MACD crossover

**Exit Signal:**
- **Take Profit:** RSI drops below 50 (neutral) or hits configured target
- **Stop Loss:** Price moves X% above entry (configurable, default 3%)
- **Time-based Exit:** Close if position open > 24h with no significant movement

**Decision Logging:**
On every evaluation: RSI value, RSI direction (rising/falling), price action, and plain-English reasoning.

### Base Strategy Interface

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class Signal:
    action: str              # "open_short" | "close_short" | "hold"
    confidence: float        # 0.0 - 1.0
    reasoning: str           # Human-readable explanation
    indicators: dict         # All indicator values at time of signal
    stop_loss: float | None
    take_profit: float | None

class BaseStrategy(ABC):
    @abstractmethod
    async def evaluate(self, pair: str, candles: pd.DataFrame, current_price: float) -> Signal:
        """Evaluate market data and return a trading signal."""
        pass

    @abstractmethod
    def get_name(self) -> str:
        pass
```

---

## Kraken API Integration

### Authentication

All private endpoints require HMAC-SHA512 signing:

```python
import hashlib
import hmac
import base64
import time
import urllib.parse

def sign_request(api_secret: str, urlpath: str, data: dict) -> str:
    """Generate Kraken API signature."""
    postdata = urllib.parse.urlencode(data)
    encoded = (str(data['nonce']) + postdata).encode()
    message = urlpath.encode() + hashlib.sha256(encoded).digest()
    mac = hmac.new(base64.b64decode(api_secret), message, hashlib.sha512)
    return base64.b64encode(mac.digest()).decode()
```

### Key Endpoints

| Purpose | Method | Endpoint | Notes |
|---------|--------|----------|-------|
| Account Balance | POST | `/0/private/Balance` | Check available funds |
| Trade Balance | POST | `/0/private/TradeBalance` | Margin/equity info |
| Open Positions | POST | `/0/private/OpenPositions` | Active short positions |
| Place Order | POST | `/0/private/AddOrder` | Core: `type=sell` + `leverage` = short |
| Cancel Order | POST | `/0/private/CancelOrder` | By order ID |
| OHLC Data | GET | `/0/public/OHLC` | Historical candles for indicators |
| Ticker | GET | `/0/public/Ticker` | Current price snapshot |

### WebSocket Feeds

| Feed | URL | Purpose |
|------|-----|---------|
| Public Market Data | `wss://ws.kraken.com` | Subscribe to `ticker`, `ohlc`, `book` channels |
| Private Account | `wss://ws-auth.kraken.com` | Order updates, position changes (requires WS token via REST) |

### Short Order Example

```python
async def open_short(self, pair: str, volume: float, leverage: str = "3:1",
                     stop_loss: float = None, take_profit: float = None) -> dict:
    params = {
        "pair": pair,
        "type": "sell",
        "ordertype": "market",
        "volume": str(volume),
        "leverage": leverage,
    }
    if stop_loss:
        params["close[ordertype]"] = "stop-loss"
        params["close[price]"] = str(stop_loss)
    if take_profit:
        params["close[ordertype]"] = "take-profit"
        params["close[price]"] = str(take_profit)

    return await self._private_request("/0/private/AddOrder", params)
```

---

## Risk Management Rules

The `RiskManager` class enforces these rules before any trade is executed:

1. **Position Size Limit:** No single trade can risk more than `max_position_pct` of total account equity
2. **Open Position Limit:** Maximum `max_open_positions` concurrent positions
3. **Daily Loss Kill Switch:** If cumulative daily P&L drops below `-max_daily_loss_pct`, the bot automatically stops and sends a notification to the dashboard
4. **Mandatory Stop Loss:** Every trade MUST have a stop-loss. If a strategy doesn't provide one, the risk manager applies the default
5. **Leverage Cap:** Never exceed the configured leverage setting, regardless of strategy request
6. **Cooldown Period:** After a stop-loss is hit, enforce a configurable cooldown before the same strategy can open a new position on the same pair (default: 15 minutes)

```python
class RiskManager:
    async def check_trade(self, signal: Signal, account_balance: float,
                          open_positions: list, daily_pnl: float) -> RiskDecision:
        """Returns approved/rejected with detailed reasoning."""
        pass

    async def enforce_kill_switch(self, daily_pnl: float, max_loss_pct: float) -> bool:
        """Returns True if bot should be emergency stopped."""
        pass
```

---

## AI/LLM Integration (Optional Enhancement)

When `use_ai_reasoning` is enabled in settings, the system calls Claude via the Anthropic SDK to provide enhanced trade reasoning:

**When to call the LLM:**
- Before opening a position: provide market context and ask for analysis
- On significant market moves while positions are open
- For daily summary generation

**Prompt structure:**
```
You are a crypto trading analyst. Given the following market data and technical indicators,
provide a brief analysis of whether opening a short position is advisable.

Pair: {pair}
Current Price: {price}
Strategy Signal: {signal.action} (confidence: {signal.confidence})
Indicators: {signal.indicators}
Recent Price Action: {last_20_candles_summary}
Current Open Positions: {positions}
Account Risk Exposure: {risk_pct}%

Provide:
1. Your assessment (agree/disagree with the signal)
2. Key risks to watch
3. Suggested adjustments to stop-loss/take-profit if any
```

**Important:** The LLM does NOT make trading decisions. The strategy engine decides; the LLM provides supplementary reasoning that is logged in the Decision model for human review.

---

## API Endpoints

### Bot Control
```
POST /api/bot/start          → Start the trading engine
POST /api/bot/stop           → Stop the trading engine (close no positions)
POST /api/bot/emergency-stop → Stop + close all open positions
GET  /api/bot/status         → { "active": bool, "uptime": str, "strategies": [...] }
```

### Trades
```
GET  /api/trades              → List all trades (paginated, filterable by strategy/status/date)
GET  /api/trades/{id}         → Single trade detail
GET  /api/trades/stats        → Aggregate stats: win rate, total P&L, avg hold time, Sharpe ratio
GET  /api/trades/active       → Currently open positions
```

### Decisions
```
GET  /api/decisions           → List all decisions (paginated, filterable)
GET  /api/decisions/{id}      → Single decision with full reasoning
GET  /api/decisions/rejected  → Only rejected trade signals with reasoning
```

### Market Data
```
GET  /api/market/ticker/{pair}    → Current price data
GET  /api/market/ohlc/{pair}      → Historical candles
WS   /ws/market                   → Real-time market data stream
WS   /ws/trades                   → Real-time trade/position updates
WS   /ws/decisions                → Real-time decision feed
```

### Settings
```
GET  /api/settings            → Current configuration (API keys masked)
PUT  /api/settings            → Update configuration
PUT  /api/settings/risk       → Update risk parameters only
PUT  /api/settings/strategies → Update strategy parameters only
```

---

## Frontend Pages

### 1. Dashboard (`/`)

**Layout:**
- **Header Bar:** Bot status indicator (green/red dot), Start/Stop button (prominent), current account equity, daily P&L
- **Summary Cards Row:** Total P&L (all-time), Win Rate %, Open Positions count, Daily P&L
- **P&L Chart:** Line chart showing cumulative P&L over time (filterable: 24h, 7d, 30d, all)
- **Active Positions Table:** Pair, entry price, current price, unrealised P&L, strategy, duration, close button
- **Recent Trades Table:** Sortable/filterable table of closed trades with: pair, direction, entry/exit price, P&L, P&L%, strategy, duration

**Real-time:** WebSocket updates for active positions (price, P&L) and new trade notifications.

### 2. Trade Reasoning (`/reasoning`)

**Layout:**
- **Filter Bar:** Filter by strategy, action type (opened/rejected/closed), date range, pair, confidence level
- **Decision Timeline:** Chronological feed of all decisions, each as a card showing:
  - Timestamp
  - Strategy name + pair
  - Action taken (with colour coding: green=profitable close, red=loss, yellow=rejected, blue=opened)
  - Confidence score (visual bar)
  - Technical indicators at time of decision (mini table)
  - Plain-English reasoning text
  - AI analysis (expandable, if enabled)
  - Link to associated trade (if action was taken)

### 3. Market Feed (`/market`)

**Layout:**
- **Pair Selector:** Dropdown/tabs for active trading pairs
- **Candlestick Chart:** Full TradingView-style chart with:
  - Bollinger Bands overlay
  - RSI indicator panel below
  - Trade entry/exit markers on the chart
  - Current position indicator
- **Order Book:** Real-time bid/ask depth visualisation
- **Ticker Bar:** Live price, 24h change, 24h volume, funding rate

**Real-time:** WebSocket-driven, updates every tick.

### 4. Settings (`/settings`)

**Layout — grouped in tabs or sections:**

**API Keys:**
- Kraken API Key + Secret (password fields, masked, with test connection button)
- LLM API Key (if AI reasoning is enabled)

**LLM Configuration:**
- Provider dropdown (Anthropic / None)
- Model selector (claude-sonnet-4-20250514, etc.)
- Toggle: Enable AI reasoning on trade decisions
- Test prompt button

**Risk Management:**
- Max position size (% of account) — slider + input
- Max open positions — number input
- Default leverage — dropdown (2:1, 3:1, 5:1)
- Stop-loss % — slider + input
- Take-profit % — slider + input
- Max daily loss % (kill switch threshold) — slider + input with warning colour
- Trailing stop toggle
- Cooldown period after stop-loss (minutes)

**Strategy Parameters:**
- **Mean Reversion:** BB period, BB std dev, timeframe, volume confirmation multiplier
- **RSI Reversal:** RSI period, overbought threshold, oversold threshold, timeframe

**Trading Pairs:**
- Multi-select of available Kraken pairs
- Add/remove active pairs

All settings changes should require a "Save" confirmation and take effect immediately if the bot is running (hot reload).

---

## Implementation Order

Build in this sequence to ensure each phase is testable:

### Phase 1: Foundation
1. Project scaffolding (backend + frontend, configs, deps)
2. SQLite database models + migrations
3. Settings management (config loading, encryption for API keys)
4. Kraken REST API client (auth, signing, basic calls)

### Phase 2: Core Trading
5. Kraken WebSocket client (market data stream)
6. Strategy engine: Mean Reversion implementation
7. Strategy engine: RSI Reversal implementation
8. Risk Manager
9. Trading Engine (orchestrator: ties strategies + risk + execution)
10. Decision logging service

### Phase 3: API Layer
11. FastAPI routes: bot control (start/stop)
12. FastAPI routes: trades + stats
13. FastAPI routes: decisions
14. FastAPI routes: settings
15. WebSocket endpoints for dashboard push

### Phase 4: Frontend
16. Project setup (Vite + React + TS + Tailwind + shadcn)
17. Layout shell (sidebar, header with bot controls)
18. Settings page (get this working first — needed to configure API keys)
19. Market Feed page (live chart)
20. Dashboard page (trade overview, P&L)
21. Trade Reasoning page (decision timeline)

### Phase 5: Polish & Safety
22. Error handling and retry logic for Kraken API
23. Graceful shutdown (close WebSockets, save state)
24. Input validation and API key encryption
25. Paper trading mode (simulate trades without real orders)
26. Unit tests for strategies and risk manager

---

## Critical Safety Requirements

1. **Paper Trading First:** Include a `paper_trading` mode that simulates order execution against real market data but does not place actual orders. This MUST be the default mode.
2. **API Key Encryption:** Never store Kraken or LLM API keys in plaintext. Use Fernet symmetric encryption with a local key file.
3. **Rate Limiting:** Respect Kraken's rate limits (15 calls per countdown period for private endpoints). Implement a rate limiter in the Kraken client.
4. **Graceful Degradation:** If the Kraken WebSocket disconnects, fall back to REST polling. If the LLM is unavailable, continue trading without AI reasoning.
5. **Audit Trail:** Every trade action must have a corresponding Decision record. No silent trades.
6. **Kill Switch:** The daily loss kill switch must work independently of the UI — it runs in the trading engine itself.

---

## Environment Variables

```env
# Kraken (also configurable via UI)
KRAKEN_API_KEY=
KRAKEN_API_SECRET=

# LLM (also configurable via UI)
ANTHROPIC_API_KEY=
LLM_MODEL=claude-sonnet-4-20250514

# App
DATABASE_URL=sqlite:///./kraken_bot.db
ENCRYPTION_KEY=          # Auto-generated on first run if not set
BACKEND_PORT=8000
FRONTEND_PORT=5173
PAPER_TRADING=true       # Default to paper trading
LOG_LEVEL=INFO
```

---

## Key Dependencies

### Backend (Python 3.12+)
```
fastapi
uvicorn[standard]
sqlalchemy
alembic
websockets
httpx                    # Async HTTP client for Kraken REST
pandas
numpy
ta                       # Technical analysis library (ta-lib alternative, pure Python)
anthropic                # Anthropic SDK for Claude
cryptography             # Fernet encryption for API keys
pydantic-settings
python-dotenv
pytest
pytest-asyncio
```

### Frontend
```
react
react-router-dom
typescript
vite
tailwindcss
@shadcn/ui
recharts                 # Or lightweight-charts for TradingView-style
lucide-react             # Icons
axios
```

---

## Notes for Claude Code

- Use British English in all comments, docstrings, and UI copy (Lucas's preference)
- Use type hints throughout all Python code
- Use async/await consistently — the trading engine must be non-blocking
- All API responses should follow a consistent envelope: `{ "success": bool, "data": ..., "error": str | null }`
- Frontend should handle WebSocket reconnection gracefully with exponential backoff
- Use `ta` library (not `ta-lib`) as it's pure Python and doesn't require C compilation
- The dashboard should be dark-themed by default (trading UI convention)
- Include `__init__.py` in all Python packages