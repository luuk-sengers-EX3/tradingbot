# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**kraken-short-bot** — An automated cryptocurrency trading bot for the Kraken exchange. Python/FastAPI backend with a React/TypeScript dashboard frontend. Supports paper trading, multiple strategies, AI-assisted signal analysis (Anthropic), and real-time WebSocket updates.

## Build & Run

### Backend (Python 3.12+, managed with `uv`)

```bash
cd backend

# Install dependencies
uv sync

# Run the server (port 8000)
uv run uvicorn app.main:app --reload

# Run all tests (in-memory SQLite, pytest-asyncio auto mode)
uv run pytest

# Run a single test file
uv run pytest tests/test_risk_manager.py

# Run a single test by name
uv run pytest tests/test_strategies.py -k "test_name"

# Tests with coverage
uv run pytest --cov=app

# Lint
uv run ruff check app/ tests/
uv run ruff format --check app/ tests/
```

### Frontend (React 19, Vite)

```bash
cd frontend

# Install dependencies
npm install

# Dev server (port 5173, proxies /api and /ws to backend at localhost:8000)
npm run dev

# Type-check + production build
npm run build

# Lint
npm run lint

# Format
npm run format
```

### Environment

Copy `.env.example` to `backend/.env`. Key vars: `PAPER_TRADING`, `KRAKEN_API_KEY`, `KRAKEN_API_SECRET`, `ANTHROPIC_API_KEY`, `AI_REASONING_ENABLED`. Default is paper trading mode with AI reasoning disabled.

## Architecture

### Backend (`backend/app/`)

The backend is a single FastAPI app (`app/main.py`) with startup lifespan that initializes the `TradingEngine` and `BotManager`.

**Core flow**: Kraken WebSocket candle data → Strategy evaluation → Risk check → Order execution (paper or live) → Decision logging → Dashboard WebSocket broadcast.

- **`core/trading_engine.py`** — Central orchestrator. Manages the trading loop: ingests candle data from `KrakenWebSocket`, runs strategy evaluation per pair, checks risk, executes trades, logs decisions, and optionally fires AI analysis. Supports regime-aware strategy selection.
- **`core/bot_manager.py`** — Manages multiple `TradingEngine` instances (one per bot). Handles start/stop lifecycle and emergency stop.
- **`core/risk_manager.py`** — Position limits, stop-loss, daily loss kill switch, cooldown timers.
- **`core/paper_executor.py`** — Simulates order fills with configurable fee/slippage for paper trading.
- **`core/virtual_portfolio.py`** — Tracks equity, open positions, and mark-to-market PnL during paper trading.
- **`strategy/base.py`** — `BaseStrategy` ABC and `Signal` dataclass. All strategies implement `evaluate(candles, current_position) -> Signal`. Signal actions: `open_short`, `close_short`, `open_long`, `close_long`, `hold`.
- **`strategy/`** — Six strategies: `MeanReversionStrategy`, `RSIReversalStrategy`, `TrendFollowingStrategy`, `GridTradingStrategy`, `MomentumStrategy`, `PairsTradingStrategy`. Plus `VolatilityRegimeDetector` and `position_sizer`.
- **`exchange/kraken_client.py`** — REST client for Kraken API (order placement, account info).
- **`exchange/kraken_ws.py`** — WebSocket client for real-time candle and ticker data from Kraken.
- **`ai/reasoning.py`** — Anthropic API integration for AI analysis of trading signals.
- **`api/`** — FastAPI routers: `bot`, `bots`, `trades`, `decisions`, `market`, `settings`, `test_runs`, `websocket`. All mounted under `/api` prefix except WebSocket at `/ws/dashboard`.
- **`models/`** — SQLAlchemy ORM models (`Base` in `__init__.py`): `BotSettings`, `Trade`, `Decision`, `Bot`, `BacktestResult`, `TestRun`. All use `TimestampMixin`.
- **`schemas/`** — Pydantic request/response schemas. API responses use a `{success, data, error}` envelope (see `schemas/common.py`).
- **`database.py`** — Async SQLAlchemy engine with SQLite WAL mode and `StaticPool`. `get_db` is the FastAPI dependency.

**Database**: SQLite with async via aiosqlite. Schema auto-migrates on startup (`main.py:_run_schema_migrations`). Alembic migrations in `backend/migrations/` for tracked schema changes.

### Frontend (`frontend/src/`)

React 19 SPA with react-router-dom, Tailwind CSS, and shadcn/ui (Radix primitives).

- **Pages**: Dashboard (`/`), AI Reasoning (`/reasoning`), Market (`/market`), Settings (`/settings`), Bot Settings (`/bots`), Backtest (`/backtest`).
- **`lib/api.ts`** — Axios wrapper (`apiGet`, `apiPost`, `apiPut`, `apiDelete`) that unwraps the `{success, data, error}` envelope. Base URL `/api` proxied by Vite to the backend.
- **`lib/ws.ts`** — `ReconnectingWebSocket` class with exponential backoff.
- **`context/websocket-context.tsx`** — React context providing pub/sub for WebSocket message types. Hooks subscribe to specific message types (`bot_status`, `position_update`, `decision_new`, `kill_switch`, `pnl_tick`).
- **`hooks/`** — Data-fetching hooks: `use-bot-status`, `use-trades`, `use-decisions`, `use-pnl`, `use-market-data`, `use-positions`, `use-settings`, `use-bots`, `use-kill-switch`, `use-pair-info`.
- **`components/ui/`** — shadcn/ui primitives (button, card, dialog, input, select, switch, table, toast, etc.).
- **`types/`** — TypeScript interfaces: `api.ts`, `bot.ts`, `decision.ts`, `market.ts`, `settings.ts`, `trade.ts`, `ws.ts`.

### Communication

- REST API: Frontend → Backend via `/api/*` (Vite proxy in dev)
- WebSocket: Frontend ↔ Backend via `/ws/dashboard` for real-time events
- WebSocket message types: `bot_status`, `position_update`, `pnl_tick`, `kill_switch`, `decision_new`, `error`

## Testing

Backend tests use an in-memory SQLite database (configured in `tests/conftest.py`). The `test_client` fixture overrides `get_db` and provides an `httpx.AsyncClient` for API testing. All async tests run via `pytest-asyncio` with `asyncio_mode = "auto"`.

## Key Conventions

- API responses always use `{success: bool, data: T | null, error: string | null}` envelope
- Fernet encryption for stored API secrets (`config.py:get_fernet`)
- Paper trading is the default mode; env var `PAPER_TRADING=true` and DB setting both control it
- `TradingEngine` can be instantiated standalone (global settings) or per-bot (via `bot_config` parameter from `BotManager`)
- Frontend uses `@` path alias mapped to `frontend/src/`
