# kraken-short-bot — Cycle 1 Task Plan

> Generated 2026-03-17. Covers backend only (Cycle 1). Frontend (Cycle 2) tasks to follow.

---

## Architectural Decisions (Read Before Starting)

| ID | Decision |
|----|----------|
| AD-1 | Use async SQLAlchemy with `aiosqlite`. Inject `AsyncSession` via FastAPI `Depends`. Services receive session as parameter. |
| AD-2 | Every API endpoint returns `{"success": bool, "data": ..., "error": str \| null}`. Define generic `ApiResponse` in `app/schemas/common.py`. |
| AD-3 | Trading engine runs as an `asyncio.Task` inside the FastAPI process, stored in `app.state.trading_engine`. |
| AD-4 | Fernet key file (`.fernet.key`) auto-generated on first run. Added to `.gitignore`. |
| AD-5 | Integer autoincrement PKs (not UUIDs). SQLite + integers = simpler and faster. |
| AD-6 | `BaseStrategy` abstract class with `async def evaluate(candles, current_position) -> Signal`. Both strategies inherit it. |
| AD-7 | Use `ta` library only (`ta.volatility.BollingerBands`, `ta.momentum.RSIIndicator`). Never use `ta-lib`. |
| AD-8 | Python `logging` module. Format: `[timestamp] [level] [component] message`. |
| AD-9 | Alembic configured for async. `env.py` uses `run_async`. Never use `Base.metadata.create_all()`. |
| AD-10 | `PAPER_TRADING` env var always wins over DB setting. Default: `true`. |

---

## Parallelisation Map

```
T-01 → T-02 → T-03 → T-04, T-05, T-06 (parallel)
                   ↓
                  T-07 → T-08 → T-09
                                  ↓
T-10 → T-11, T-12, T-13 (parallel)
T-02 → T-14, T-15, T-18 (parallel)
T-16, T-17 (after T-03, T-05/T-06)
T-19 (after T-09)
T-20 (after T-10–T-19 all done)
T-21–T-25 (all parallel, after T-09 + services)
T-26 → T-27, T-28, T-29, T-30 (T-27+T-28 parallel; T-29+T-30 parallel)
```

---

## Phase 1: Foundation

### T-01 — Project Scaffolding and Package Setup
- **Complexity:** S
- **Dependencies:** None
- **Files:**
  - `backend/pyproject.toml` — Python 3.12+, all deps (fastapi, uvicorn[standard], websockets, httpx, pandas, numpy, ta, anthropic, cryptography, pydantic-settings, python-dotenv, sqlalchemy[asyncio], aiosqlite, alembic). Dev deps: pytest, pytest-asyncio, pytest-cov, httpx, ruff.
  - `backend/alembic.ini` — placeholder sqlalchemy.url (overridden in env.py)
  - All `__init__.py` stubs: `app/`, `app/models/`, `app/api/`, `app/core/`, `app/strategy/`, `app/exchange/`, `app/ai/`, `tests/`, `tests/fixtures/`
  - `backend/alembic/env.py` — stub, updated in T-07
  - `backend/alembic/versions/.gitkeep`
  - `.env.example` — `PAPER_TRADING=true`, `LOG_LEVEL=INFO`, `DATABASE_URL=sqlite+aiosqlite:///./kraken_bot.db`, `FERNET_KEY_FILE=.fernet.key`, `KRAKEN_API_KEY=`, `KRAKEN_API_SECRET=`, `ANTHROPIC_API_KEY=`, `AI_REASONING_ENABLED=false`
  - `.gitignore` — `__pycache__/`, `*.pyc`, `.env`, `.fernet.key`, `kraken_bot.db`, `*.db`, `.venv/`, `node_modules/`, `.ruff_cache/`, `dist/`, `build/`
- **Notes:** Run `uv sync` after pyproject.toml is created to verify dependency resolution. All `__init__.py` start empty.

### T-02 — Configuration Module
- **Complexity:** M
- **Dependencies:** T-01
- **Files:** `backend/app/config.py`
- **Notes:**
  - `pydantic-settings` `BaseSettings` with `model_config = SettingsConfigDict(env_file=".env")`.
  - Fields: `paper_trading: bool = True`, `log_level: str = "INFO"`, `database_url: str`, `fernet_key_file: str`, `cors_origins: list[str] = ["http://localhost:5173"]`, `kraken_api_key: str = ""`, `kraken_api_secret: str = ""`, `anthropic_api_key: str = ""`, `ai_reasoning_enabled: bool = False`.
  - Method `get_fernet_key() -> bytes`: reads from file, auto-generates + writes if missing (log warning).
  - Helper `get_fernet() -> Fernet`.
  - Singleton `settings = Settings()`. FastAPI dep `get_settings()`.

### T-03 — Database Engine, Session, and Base Model
- **Complexity:** S
- **Dependencies:** T-02
- **Files:** `backend/app/database.py`, update `backend/app/models/__init__.py`
- **Notes:**
  - `create_async_engine(settings.database_url, echo=False)` + `async_sessionmaker`.
  - `get_db()` async generator dependency.
  - `Base` using SQLAlchemy 2.x `DeclarativeBase`. `TimestampMixin` with `created_at`/`updated_at`.
  - `alembic/env.py` configured with async engine + `Base.metadata` as `target_metadata`.

### T-04 — Settings Model
- **Complexity:** M
- **Dependencies:** T-03
- **Files:** `backend/app/models/settings.py`
- **Notes:**
  - Single-row table `settings` (always row id=1).
  - Encrypted string columns: `kraken_api_key`, `kraken_api_secret`, `anthropic_api_key` (Fernet ciphertext, nullable).
  - Risk params: `max_position_pct=5.0`, `max_open_positions=3`, `stop_loss_pct=2.0`, `max_daily_loss_pct=5.0`, `cooldown_minutes=30`.
  - Strategy params: `bb_period=20`, `bb_std_dev=2.0`, `rsi_period=14`, `rsi_overbought=70`, `rsi_neutral=50`, `volume_multiplier=1.5`.
  - Other: `active_pairs="XBT/USD"` (comma-separated), `paper_trading=True`, `ai_reasoning_enabled=False`, `candle_interval=5`.
  - Static methods: `encrypt_value()`, `decrypt_value()`, `mask_key()` (returns `"****" + last4`).

### T-05 — Trade Model
- **Complexity:** S
- **Dependencies:** T-03
- **Files:** `backend/app/models/trade.py`
- **Notes:**
  - Table `trades`. Fields: `id`, `pair`, `strategy`, `entry_price`, `exit_price`, `quantity`, `paper=True`, `opened_at`, `closed_at`, `pnl`, `status="open"` (open/closed/cancelled).
  - Relationship: `decisions: Mapped[list["Decision"]]`.
  - Use `TimestampMixin`.

### T-06 — Decision Model
- **Complexity:** S
- **Dependencies:** T-03, T-05
- **Files:** `backend/app/models/decision.py`
- **Notes:**
  - Table `decisions`. Fields: `id`, `timestamp`, `strategy`, `pair`, `action` (open_short/close_short/hold/rejected), `confidence`, `indicators` (JSON string, Text column), `reasoning`, `ai_analysis` (nullable), `trade_id` FK.
  - Relationship: `trade: Mapped["Trade" | None]`.
  - Use `TimestampMixin`.

### T-07 — Initial Alembic Migration
- **Complexity:** S
- **Dependencies:** T-04, T-05, T-06
- **Files:** `backend/alembic/versions/001_initial_schema.py` (auto-generated)
- **Notes:**
  - Import all three models in `app/models/__init__.py` so `Base.metadata` is populated.
  - Run: `cd backend && alembic revision --autogenerate -m "initial schema"`.
  - Run: `cd backend && alembic upgrade head` to verify it applies cleanly.

### T-08 — Pydantic Schemas
- **Complexity:** M
- **Dependencies:** T-04, T-05, T-06
- **Files:** `backend/app/schemas/` — `__init__.py`, `common.py`, `settings.py`, `trade.py`, `decision.py`, `bot.py`
- **Notes:**
  - `common.py`: generic `ApiResponse[T]` with `success`, `data`, `error`. Helpers `success_response()`, `error_response()`.
  - `settings.py`: `SettingsResponse` (masked keys), `SettingsUpdate` (optional fields, validators: `bb_period>=2`, `rsi_period>=2`, `stop_loss_pct>0`, `max_position_pct` 0–100, etc.).
  - `trade.py`: `TradeResponse` with computed `pnl_percentage`. `TradeListResponse`.
  - `decision.py`: `DecisionResponse` (indicators as `dict`). `DecisionFilters` query params.
  - `bot.py`: `BotStatusResponse(active, uptime_seconds, active_pairs, paper_trading, open_positions)`.

### T-09 — FastAPI Application Entry Point
- **Complexity:** M
- **Dependencies:** T-02, T-03, T-08
- **Files:** `backend/app/main.py`
- **Notes:**
  - `lifespan` async context manager (not deprecated `on_event`).
  - Startup: configure logging formatter, init `TradingEngine` → `app.state.trading_engine`.
  - Shutdown: stop engine, close DB engine.
  - CORS middleware: `settings.cors_origins` only.
  - Register all routers under `/api` prefix. WebSocket at `/ws/dashboard`.
  - `GET /api/health` returns `{"success": true, "data": {"status": "ok"}}`.
  - Never call `Base.metadata.create_all()`.

---

## Phase 2: Core Trading Logic

### T-10 — Strategy Base Class and Signal Model
- **Complexity:** S
- **Dependencies:** T-01
- **Files:** `backend/app/strategy/base.py`
- **Notes:**
  - `@dataclass Signal`: `action`, `confidence`, `indicators: dict`, `reasoning`, `stop_loss=None`, `take_profit=None`, `strategy=""`, `pair=""`.
  - `BaseStrategy(ABC)`: abstract `async def evaluate(candles: pd.DataFrame, current_position: Trade | None) -> Signal`. Abstract property `name: str`.
  - Candle DataFrame contract: columns `timestamp, open, high, low, close, volume`.

### T-11 — Mean Reversion Strategy
- **Complexity:** M
- **Dependencies:** T-10
- **Files:** `backend/app/strategy/mean_reversion.py`
- **Notes:**
  - Params: `bb_period=20`, `bb_std_dev=2.0`, `rsi_period=14`, `rsi_threshold=65`, `volume_multiplier=1.5`, `stop_loss_pct=2.0`.
  - Guard: `len(candles) < max(bb_period, rsi_period)` → hold + reasoning.
  - Use `ta.volatility.BollingerBands`, `ta.momentum.RSIIndicator`.
  - Entry (no current position): close > BB upper AND volume > multiplier*avg AND RSI > threshold.
  - Exit: close <= SMA → "take_profit_target"; price >= entry*(1+stop_loss/100) → "stop_loss".
  - Indicators dict: `bb_upper, bb_middle, bb_lower, rsi, volume, volume_avg, close`.
  - Satisfies: Mean Reversion AC-01 through AC-04.

### T-12 — RSI Reversal Strategy
- **Complexity:** M
- **Dependencies:** T-10
- **Files:** `backend/app/strategy/rsi_reversal.py`
- **Notes:**
  - Params: `rsi_period=14`, `rsi_overbought=70`, `rsi_neutral=50`, `stop_loss_pct=2.0`, `max_hold_hours=24`, `min_price_movement_pct=1.0`.
  - Guard: `len(candles) < rsi_period + 2` → hold.
  - Use `ta.momentum.RSIIndicator`. Track current + previous RSI.
  - Entry (no position): prev RSI > overbought AND current RSI < prev RSI.
  - Exit: RSI < neutral → "rsi_neutral"; held >24h with <1% movement → "time_exit"; price >= entry*(1+stop_loss/100) → "stop_loss".
  - Indicators dict: `rsi, rsi_previous, close, entry_price, hold_hours`.
  - Satisfies: RSI Reversal AC-01 through AC-04.

### T-13 — Risk Manager
- **Complexity:** L
- **Dependencies:** T-10, T-05
- **Files:** `backend/app/core/risk_manager.py`
- **Notes:**
  - `@dataclass RiskDecision`: `approved: bool`, `reason: str = ""`, `amended_stop_loss: float | None = None`.
  - Class `RiskManager` with params from Settings.
  - Internal state: `_cooldowns: dict[str, datetime]`, `_daily_pnl: float`, `_kill_switch_triggered: bool`.
  - `async def check_trade(signal, equity, open_positions) -> RiskDecision`: check kill switch → position size → max positions → cooldown → amend stop_loss → approve.
  - `def check_kill_switch(daily_pnl, equity) -> bool`: triggers if `daily_pnl/equity*100 < -max_daily_loss_pct`. Sets internal flag.
  - `def activate_cooldown(pair)`, `def reset_daily_pnl()`, `def update_daily_pnl(pnl)`.
  - Satisfies: Risk Manager AC-01 through AC-05.

### T-14 — Kraken REST Client
- **Complexity:** L
- **Dependencies:** T-02
- **Files:** `backend/app/exchange/kraken_client.py`
- **Notes:**
  - Class `KrakenClient` using `httpx.AsyncClient`.
  - HMAC-SHA512 signing: `HMAC-SHA512(url_path, SHA256(nonce+data), base64_decode(api_secret))`. Nonce = `str(int(time.time()*1000))`.
  - Token bucket rate limiter: 15 tokens, ~1 token per 3s refill. `async def _wait_for_rate_limit()`.
  - Public: `get_ticker(pair)`, `get_ohlc(pair, interval=5) -> pd.DataFrame`, `get_order_book(pair, count=25)`.
  - Private: `get_balance()`, `get_open_positions()`, `add_order(...)`, `cancel_order(txid)`, `get_ws_token()`.
  - `async def test_connection() -> bool`. `async def close()`.
  - Custom `KrakenApiError` exception. Instantiable without keys for public-only calls.

### T-15 — Kraken WebSocket Client
- **Complexity:** L
- **Dependencies:** T-02, T-14
- **Files:** `backend/app/exchange/kraken_ws.py`
- **Notes:**
  - Class `KrakenWebSocket`. Constructor: `pairs`, `interval`, `on_candle: Callable`, `on_ticker: Callable`.
  - Connect to `wss://ws.kraken.com/v2`, subscribe `ohlc` + `ticker` channels.
  - Reconnection: exponential backoff (1, 2, 4, 8, max 30s). After 3 failures → REST polling fallback.
  - State: `_connected`, `_fallback_mode`, `_reconnect_attempts`.
  - Candle callback receives dict/DataFrame row that engine appends to buffer.

### T-16 — Trade Service
- **Complexity:** M
- **Dependencies:** T-05, T-03, T-08
- **Files:** `backend/app/core/trade_service.py`
- **Notes:**
  - All methods take `db: AsyncSession`.
  - `create_trade(db, pair, strategy, entry_price, quantity, paper) -> Trade`.
  - `close_trade(db, trade_id, exit_price) -> Trade`: P&L for short = `(entry_price - exit_price) * quantity`.
  - `get_trade(db, trade_id)`, `list_trades(db, status, pair, strategy, page, per_page)`, `get_open_trades(db)`.
  - `get_daily_pnl(db, date) -> float`, `get_trade_stats(db) -> dict` (win_rate, total_pnl, trade_count, Sharpe).

### T-17 — Decision Service
- **Complexity:** S
- **Dependencies:** T-06, T-03, T-08
- **Files:** `backend/app/core/decision_service.py`
- **Notes:**
  - All methods take `db: AsyncSession`.
  - `create_decision(db, strategy, pair, action, confidence, indicators, reasoning, ai_analysis=None, trade_id=None) -> Decision | None`.
  - `update_decision_trade(db, decision_id, trade_id)`, `update_decision_ai_analysis(db, decision_id, ai_analysis)`.
  - `get_decision(db, decision_id)`, `list_decisions(db, strategy, pair, action, page, per_page)`.
  - All writes wrapped in try/except — log to stderr on DB error, return None. Never propagate. Satisfies Decision Logging error state.

### T-18 — AI Reasoning Module
- **Complexity:** M
- **Dependencies:** T-02, T-10
- **Files:** `backend/app/ai/reasoning.py`
- **Notes:**
  - Class `AIReasoning(api_key, enabled)`.
  - `async def analyse_signal(signal, candles, market_context=None) -> str | None`.
  - If not enabled or no key → return None immediately.
  - Call `anthropic.AsyncAnthropic(...).messages.create(model="claude-sonnet-4-20250514", max_tokens=500, ...)`.
  - Timeout: 10s via `asyncio.wait_for`.
  - On ANY exception: log + return None. Never raise. Satisfies Decision Logging AC-03/AC-04.

### T-19 — Dashboard WebSocket Manager
- **Complexity:** M
- **Dependencies:** T-09
- **Files:** `backend/app/api/websocket.py`
- **Notes:**
  - Class `ConnectionManager`: `set` of active `WebSocket` connections.
  - Methods: `connect()`, `disconnect()`, `broadcast(message: dict)`, `send_personal()`.
  - Message type constants: `POSITION_UPDATE`, `PNL_TICK`, `KILL_SWITCH`, `BOT_STATUS`, `DECISION_NEW`, `ERROR`.
  - Module-level singleton `manager = ConnectionManager()` — trading engine imports this.
  - FastAPI WS endpoint: sends current bot status on connect, then keep-alive receive loop.

### T-20 — Trading Engine
- **Complexity:** L
- **Dependencies:** T-10, T-11, T-12, T-13, T-14, T-15, T-16, T-17, T-18, T-19
- **Files:** `backend/app/core/trading_engine.py`
- **Notes:**
  - Class `TradingEngine`. Holds: strategies, RiskManager, KrakenClient, KrakenWebSocket, AIReasoning.
  - State: `_running`, `_task`, `_started_at`, `_candle_buffers: dict[str, pd.DataFrame]` (bounded to 500 candles), `_kill_switch_triggered`.
  - `start(db_factory)`: validate → load settings → init strategies with params → init Kraken clients → connect WS → set running → spawn `_run_loop` task → broadcast BOT_STATUS.
  - `stop()`: set `_running=False` → wait task → disconnect WS → broadcast status.
  - `emergency_stop(db)`: close all open positions (paper: update DB; live: kraken.add_order) → stop.
  - `_run_loop()`: `while _running` — for each pair+strategy → evaluate → if signal≠hold → check_trade → if approved → execute → create Decision → AI fire-and-forget → check kill switch → sleep.
  - Every code path creates a Decision record (no silent trades).
  - On unhandled exception in loop: log + set `_running=False`. Add done callback.
  - Env var `PAPER_TRADING=true` overrides all — checked before every order placement.
  - Satisfies: Bot Control AC-01–AC-05, Paper Trading AC-01/AC-02, Decision Logging AC-01/AC-02.

---

## Phase 3: API Layer

### T-21 — Settings API Routes
- **Complexity:** M
- **Dependencies:** T-04, T-08, T-09, T-14
- **Files:** `backend/app/api/settings.py`
- **Notes:**
  - `GET /api/settings`: load row 1 (return defaults if empty), mask API keys. `ApiResponse[SettingsResponse]`.
  - `PUT /api/settings`: validate `SettingsUpdate`, encrypt non-empty key fields, upsert row 1. If bot running, hot-reload strategy/risk params on engine. Return masked settings.
  - `POST /api/settings/test-connection`: decrypt stored keys → temp `KrakenClient` → `test_connection()` → success/error. 10s timeout.
  - Satisfies: Settings AC-01, AC-02, AC-04.

### T-22 — Bot Control API Routes
- **Complexity:** M
- **Dependencies:** T-09, T-20, T-08
- **Files:** `backend/app/api/bot.py`
- **Notes:**
  - `GET /api/bot/status`: return `BotStatusResponse` from `request.app.state.trading_engine`.
  - `POST /api/bot/start`: 409 if already running. 400 if live mode + no API key. Else `engine.start()`.
  - `POST /api/bot/stop`: 409 if not running. `engine.stop()`.
  - `POST /api/bot/emergency-stop`: `engine.emergency_stop()`. Return positions_closed count.
  - Satisfies: Bot Control AC-01–AC-05.

### T-23 — Trades API Routes
- **Complexity:** S
- **Dependencies:** T-08, T-16, T-09
- **Files:** `backend/app/api/trades.py`
- **Notes:**
  - `GET /api/trades`: query params `status`, `pair`, `strategy`, `page`, `per_page`. Paginated.
  - `GET /api/trades/{trade_id}`: 404 if not found.
  - `Depends(get_db)` on all routes.

### T-24 — Decisions API Routes
- **Complexity:** S
- **Dependencies:** T-08, T-17, T-09
- **Files:** `backend/app/api/decisions.py`
- **Notes:**
  - `GET /api/decisions`: query params `strategy`, `pair`, `action`, `page`, `per_page`. Deserialise indicators JSON to dict in response.
  - `GET /api/decisions/{decision_id}`: indicators deserialised. 404 if not found.

### T-25 — Market Data API Routes
- **Complexity:** S
- **Dependencies:** T-08, T-14, T-09
- **Files:** `backend/app/api/market.py`
- **Notes:**
  - `GET /api/market/ohlc/{pair}`: `interval` query param (default 5). Public Kraken endpoint (no auth needed).
  - `GET /api/market/ticker/{pair}`: public.
  - `GET /api/market/orderbook/{pair}`: `count` query param (default 25). Public.
  - KrakenClient instantiated without keys for public calls if no API key configured.

---

## Phase 4: Tests

### T-26 — Test Fixtures and Helpers
- **Complexity:** M
- **Dependencies:** T-09, T-03
- **Files:** `backend/tests/conftest.py`, `backend/tests/fixtures/candle_data.py`
- **Notes:**
  - `conftest.py`: in-memory SQLite async engine, `Base.metadata.create_all`, `db_session` fixture, `test_client` fixture (`httpx.AsyncClient` + `ASGITransport`), `trading_engine` fixture with mocked Kraken clients.
  - `candle_data.py`: `make_candles(n, base_price, trend, volatility)`, `make_bb_breakout_candles()`, `make_bb_no_signal_candles()`, `make_rsi_reversal_candles()`, `make_rsi_still_rising_candles()`, `make_insufficient_candles(n)`. Fixed numpy seeds for reproducibility.

### T-27 — Strategy Unit Tests
- **Complexity:** M
- **Dependencies:** T-11, T-12, T-26
- **Files:** `backend/tests/test_strategies.py`
- **Notes:**
  - Mean Reversion: entry all 3 conditions met (AC-01); hold on volume below threshold (AC-02); hold on RSI below threshold; take-profit exit (AC-03); stop-loss exit (AC-04); insufficient data guard.
  - RSI Reversal: entry on RSI crossed+declining (AC-01); hold on still rising (AC-02); exit on RSI neutral (AC-03); time exit (AC-04); insufficient data.
  - Target: 80%+ coverage on `strategy/`.

### T-28 — Risk Manager Unit Tests
- **Complexity:** M
- **Dependencies:** T-13, T-26
- **Files:** `backend/tests/test_risk_manager.py`
- **Notes:**
  - Position size rejection (AC-01); max positions rejection (AC-02); kill switch trigger (AC-03); default stop-loss amendment (AC-04); cooldown rejection (AC-05); approval on all clear; kill switch blocks all subsequent; daily P&L reset.
  - Target: 80%+ coverage on `risk_manager.py`.

### T-29 — API Endpoint Tests
- **Complexity:** M
- **Dependencies:** T-21, T-22, T-23, T-24, T-25, T-26
- **Files:** `backend/tests/test_api.py`
- **Notes:**
  - Settings: GET returns defaults; PUT saves+masks keys; PUT invalid params → 422.
  - Bot control: start → 200; start when running → 409; stop → 200; GET status.
  - Trades: GET returns empty list; GET/{id} invalid → 404.
  - Decisions: GET returns empty; GET with filters.
  - Mock KrakenClient throughout. All responses must match `{"success": bool, "data": ..., "error": ...}` envelope.

### T-30 — Trading Engine Integration Tests
- **Complexity:** L
- **Dependencies:** T-20, T-26
- **Files:** `backend/tests/test_trading_engine.py`
- **Notes:**
  - Mock KrakenClient + KrakenWebSocket entirely.
  - Engine starts → running status. Candle data → Decision records created. Signal approved → Trade record created. paper_trading=True → no add_order calls. engine.stop() → clean shutdown. emergency_stop → all open trades closed. Kill switch → engine stops. AI failure → trade still executes.

---

## Risks

| ID | Risk | Mitigation |
|----|------|------------|
| R-1 | SQLite concurrent writes | `check_same_thread=False`, minimal contention for single user |
| R-2 | Kraken WS v1 vs v2 | Verify current Kraken docs; use v2 if available |
| R-3 | `ta` library API | Verify class names against installed version before coding strategies |
| R-4 | Asyncio task silent death | Wrap `_run_loop` in try/except; add task done callback with error logging |
| R-5 | Paper mode without API keys | KrakenClient instantiable without keys for public endpoints |
| R-6 | Candle buffer memory | Bound buffer to last 500 candles per pair |
