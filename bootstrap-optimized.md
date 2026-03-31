# kraken-short-bot — Optimised Project Specification

## Project Overview

A full-stack, local-only application for automated cryptocurrency short trading on Kraken, implementing Mean Reversion (Bollinger Bands) and RSI Reversal strategies. The system includes a real-time React dashboard for monitoring positions, reviewing trade reasoning, and configuring risk parameters. Designed for a single user (Lucas), running on localhost with no external hosting or authentication required.

## Build Cycles

- **Cycle 1 (MVP — Backend):** Project scaffolding, database models, settings management, Kraken REST + WebSocket clients, strategy engine (both strategies), risk manager, trading engine, decision logger, all FastAPI API endpoints and WebSocket feeds. Paper trading mode fully functional. Backend is independently testable before any frontend work.
- **Cycle 2 (Frontend + Polish):** React dashboard (all 4 pages), error handling and retry logic, graceful shutdown, input validation, unit tests.

---

## User Personas

### Lucas — Solo Crypto Trader
- **Role:** Individual trader running a personal automated short-trading bot
- **Technical literacy:** High — comfortable reading code, configuring `.env` files, running CLI commands
- **Context of use:** Desktop browser (`localhost`), primarily during market hours or when monitoring overnight positions
- **Primary goal:** Run automated short strategies with clear visibility into why each trade was (or was not) taken, with safety guardrails preventing catastrophic losses
- **Key frustrations:** Silent failures, unexpected live trades when testing, no audit trail for bot decisions, UI that obscures what the bot is actually doing

---

## Primary User Journeys

### Initial Setup — Lucas
1. Clone repo, copy `.env.example` to `.env`, set `PAPER_TRADING=true`
2. Start backend (`uvicorn`), start frontend (`vite`)
3. Open dashboard at `localhost:5173`
4. Navigate to Settings, enter Kraken API key + secret, click "Test Connection"
5. Configure risk parameters (position size, max positions, stop-loss %)
6. Optionally enter Anthropic API key and enable AI reasoning
7. Select active trading pairs
8. Click "Save"

**Success condition:** Settings saved, API connection confirmed, bot ready to start.
**Failure conditions:** Invalid API key (test connection fails with clear error); encryption key missing (auto-generated on first run).

### Starting the Bot (Paper Trading) — Lucas
1. From any page, click "Start" button in the header
2. Bot status indicator turns green
3. Dashboard populates with live market data
4. Bot begins evaluating strategies on each candle close
5. First decision appears in Trade Reasoning feed within one candle interval

**Success condition:** Bot running, decisions appearing in real-time, no real orders placed.
**Failure conditions:** Kraken WebSocket fails to connect (bot falls back to REST polling, dashboard shows warning); no pairs configured (start rejected with error).

### Monitoring a Live Session — Lucas
1. Open Dashboard — see active positions with live unrealised P&L
2. Open Market Feed — view candlestick chart with BB/RSI overlays and trade markers
3. Open Trade Reasoning — review why each signal was taken or rejected
4. If concerned, click "Emergency Stop" — all positions closed immediately

**Success condition:** Full visibility into bot state; emergency stop works within one API round-trip.
**Failure conditions:** WebSocket drops (reconnect indicator shown, auto-reconnect with backoff); kill switch triggers (dashboard alert, bot halts automatically).

---

## Features & Acceptance Criteria

> This section is the direct input contract for the UX testing skill. Each feature block must be complete before task list generation begins.

---

### Feature: Bot Control — Cycle 1

**User Story:** As Lucas, I want to start and stop the trading bot from the dashboard, so that I can control when it is active without touching the terminal.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | Bot is stopped, PAPER_TRADING=true | POST /api/bot/start | Returns 200, active=true, uptime begins | Yes |
| AC-02 | Bot is running | POST /api/bot/stop | Returns 200, active=false, open positions remain open | Yes |
| AC-03 | Bot is running with open positions | POST /api/bot/emergency-stop | Returns 200, bot stopped AND all positions simulated-closed | Yes |
| AC-04 | Bot is already running | POST /api/bot/start | Returns 409 with error message | Yes |
| AC-05 | No API key configured, live mode attempted | POST /api/bot/start | Returns 400 "Kraken API key required for live trading" | Yes |

**Empty State:** Header shows "Bot Stopped" with grey status indicator and "Start" button.
**Error State:** If start fails, header shows error toast with reason; status remains stopped.

**UX Test Notes:** Use paper trading mode for all bot control tests. Mock the Kraken WebSocket to avoid real connections.

---

### Feature: Paper Trading Mode — Cycle 1

**User Story:** As Lucas, I want the bot to default to paper trading, so that I can test strategies without risking real funds.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | PAPER_TRADING=true | Strategy signals open_short | No real Kraken order placed; trade record created with paper=true | Yes |
| AC-02 | PAPER_TRADING=true, paper trade open | Exit condition met | P&L calculated against real market prices, record updated correctly | Yes |
| AC-03 | PAPER_TRADING=true | Settings UI live trading toggle | Toggle is disabled and greyed out; tooltip explains env var override | Yes |

**Empty State:** N/A — mode is always active.
**Error State:** If paper trade simulation fails internally, log error and skip trade; do not crash engine.

**UX Test Notes:** Verify no calls are made to `/0/private/AddOrder` on Kraken when paper=true. Intercept outbound HTTP to assert this.

---

### Feature: Mean Reversion Strategy — Cycle 1

**User Story:** As Lucas, I want the bot to short when price breaks above the upper Bollinger Band with volume confirmation, so that I can capture mean-reversion moves.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | Price > BB upper, volume > 1.5× avg, RSI > 65 | evaluate() called | Returns Signal(action="open_short", confidence > 0) with all indicators populated | Yes |
| AC-02 | Any entry condition not met | evaluate() called | Returns Signal(action="hold") with reasoning explaining which condition failed | Yes |
| AC-03 | Open short, price returns to SMA (middle band) | evaluate() called | Returns Signal(action="close_short", reason="take_profit_target") | Yes |
| AC-04 | Open short, price moves stop_loss_pct% above entry | evaluate() called | Returns Signal(action="close_short", reason="stop_loss") | Yes |

**Empty State:** N/A — strategy evaluates on every candle.
**Error State:** If indicator calculation fails (insufficient candle data), return Signal(action="hold", reasoning="insufficient data — need at least {period} candles").

**UX Test Notes:** Use synthetic candle DataFrames in unit tests. Test with exactly `period - 1` candles to verify insufficient-data guard.

---

### Feature: RSI Reversal Strategy — Cycle 1

**User Story:** As Lucas, I want the bot to short when RSI crosses above 70 and begins reversing, so that I can capture overbought corrections.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | RSI crossed above 70 on previous candle and is now declining | evaluate() called | Returns Signal(action="open_short") | Yes |
| AC-02 | RSI above 70 but still rising | evaluate() called | Returns Signal(action="hold") — waits for reversal confirmation | Yes |
| AC-03 | Open short, RSI drops below 50 | evaluate() called | Returns Signal(action="close_short", reason="rsi_neutral") | Yes |
| AC-04 | Open short, held > 24h with < 1% price movement | evaluate() called | Returns Signal(action="close_short", reason="time_exit") | Yes |

**Empty State:** N/A.
**Error State:** If RSI cannot be calculated (insufficient data), return Signal(action="hold", reasoning="insufficient data").

**UX Test Notes:** Test AC-01 with a candle sequence where RSI peaks at 72 then drops to 69 — must trigger. Test AC-02 with RSI at 71 and still rising — must hold.

---

### Feature: Risk Manager — Cycle 1

**User Story:** As Lucas, I want all trades to be validated against risk rules before execution, so that no single trade or bad day can wipe out my account.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | Signal would use more than max_position_pct of equity | check_trade() | Returns RiskDecision(approved=False, reason="position size limit exceeded") | Yes |
| AC-02 | Current open positions = max_open_positions | check_trade() | Returns RiskDecision(approved=False, reason="max concurrent positions reached") | Yes |
| AC-03 | Daily cumulative P&L < -max_daily_loss_pct of equity | enforce_kill_switch() | Returns True; trading engine stops; kill switch event broadcast to dashboard WebSocket | Yes |
| AC-04 | Signal has no stop_loss value | check_trade() | Default stop_loss_pct applied; trade approved with amended signal | Yes |
| AC-05 | Strategy hit stop-loss on same pair within cooldown window | check_trade() | Returns RiskDecision(approved=False, reason="cooldown active, Xm remaining") | Yes |

**Empty State:** N/A.
**Error State:** If account balance cannot be fetched from Kraken, reject all trades with reason "unable to verify account balance".

**UX Test Notes:** Test AC-03 by setting max_daily_loss_pct=1.0 and injecting a -2% daily P&L. Assert bot stops and WebSocket message received.

---

### Feature: Decision Logging — Cycle 1

**User Story:** As Lucas, I want every strategy evaluation to be logged with full context, so that I can understand exactly why the bot did or did not trade.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | Any strategy evaluation occurs | evaluate() completes | Decision record created with timestamp, strategy, pair, action, all indicator values, and plain-English reasoning | Yes |
| AC-02 | Trade is executed after a signal | Trade record created | Decision record updated with trade_id FK | Yes |
| AC-03 | AI reasoning enabled and LLM available | Signal generated | LLM called with market context; ai_analysis stored in Decision record | Yes |
| AC-04 | LLM unavailable (timeout or API error) | Signal generated with AI enabled | Decision logged without ai_analysis; bot continues trading without interruption | Yes |

**Empty State:** N/A.
**Error State:** If decision write fails (DB error), log to stderr and continue — never let a logging failure stop trade execution.

**UX Test Notes:** For AC-03/AC-04, mock the Anthropic SDK. Assert graceful degradation by raising a simulated timeout.

---

### Feature: Dashboard Page — Cycle 2

**User Story:** As Lucas, I want a single-page overview of bot status, active positions, and P&L, so that I can assess performance at a glance.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | Active positions exist | User opens Dashboard | Positions table shows pair, entry price, current price, unrealised P&L — updating in real-time via WebSocket | Yes |
| AC-02 | No open positions | User opens Dashboard | Active positions table shows empty state: "No open positions" | Yes |
| AC-03 | User clicks Stop in header | Bot is running | Confirmation modal appears; on confirm, bot stops, status indicator turns red, button changes to "Start" | Yes |
| AC-04 | Kill switch triggers while Dashboard is open | Bot running | Alert notification displayed: "Kill switch triggered — bot stopped automatically" | Yes |

**Empty State:** Active positions table: "No open positions." Recent trades table: "No completed trades yet."
**Loading State:** Skeleton rows in tables while initial data loads.
**Error State:** If WebSocket connection lost, banner: "Live updates paused — reconnecting…"

**UX Test Notes:** Use mock WebSocket server to inject position updates and kill-switch events. Test AC-04 by pushing a kill-switch event message through the mock WebSocket.

---

### Feature: Trade Reasoning Page — Cycle 2

**User Story:** As Lucas, I want to browse and filter the decision log, so that I can understand the bot's reasoning and identify patterns in rejected or losing signals.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | Decisions exist in DB | User opens Trade Reasoning | Decision cards rendered chronologically with strategy name, pair, action (colour-coded), confidence bar, indicators mini-table, reasoning text | Yes |
| AC-02 | User selects a strategy filter | Decision list loaded | Only decisions for selected strategy displayed | Yes |
| AC-03 | No decisions exist | User opens page | Empty state: "No trade decisions yet. Start the bot to begin." | Yes |
| AC-04 | Decision has ai_analysis | User views a decision card | AI analysis section visible and expandable via toggle | Yes |

**Empty State:** "No trade decisions yet. Start the bot to begin."
**Loading State:** Skeleton decision cards.
**Error State:** "Failed to load decisions — please refresh."

**UX Test Notes:** Seed DB with at least 10 decisions across both strategies (mix of open/close/hold/rejected actions) before running tests.

---

### Feature: Market Feed Page — Cycle 2

**User Story:** As Lucas, I want a live candlestick chart with indicator overlays and an order book, so that I can visually understand the market conditions the bot is acting on.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | WebSocket connected | User opens Market Feed | Candlestick chart renders with Bollinger Bands overlay and RSI panel below | Yes |
| AC-02 | Trades exist for displayed pair | Chart loaded | Entry markers (▲) and exit markers (▼) visible at correct price levels on chart | Yes |
| AC-03 | WebSocket disconnects mid-session | User is on Market Feed | "Reconnecting…" indicator shown on chart; auto-reconnects with exponential backoff (max 30s) | Yes |
| AC-04 | User switches pair via selector | New pair selected | Chart and order book both update to reflect new pair within 2 seconds | Yes |

**Empty State:** Chart shows "Waiting for market data…" spinner until first candle arrives.
**Loading State:** Chart skeleton until WebSocket delivers initial OHLC payload.
**Error State:** "Unable to connect to market feed. Check your connection."

**UX Test Notes:** Mock WebSocket server for chart tests. For AC-03, disconnect the mock server and verify reconnect attempt fires within 1 second.

---

### Feature: Settings Page — Cycle 2

**User Story:** As Lucas, I want to configure API keys, risk parameters, and strategy settings via the UI, so that I don't need to edit files or restart the bot to change configuration.

**Acceptance Criteria:**

| # | Given | When | Then | Automatable |
|---|-------|------|------|-------------|
| AC-01 | User enters Kraken API key and clicks Save | Valid key format | Key stored encrypted in DB; displayed masked in UI (shows last 4 characters only) | Yes |
| AC-02 | User clicks "Test Connection" | API key entered in field | GET /api/settings/test-connection called; success message or specific error shown within 5 seconds | Yes |
| AC-03 | PAPER_TRADING=true set in environment | User opens Settings | Live trading toggle rendered as disabled with tooltip: "Set PAPER_TRADING=false in .env to enable live trading" | Yes |
| AC-04 | User updates a risk parameter | Bot is running | New value takes effect on next trade evaluation (hot reload); no restart required | Partial |
| AC-05 | User submits invalid strategy parameter (e.g. RSI period = 0) | Save clicked | Inline validation error shown next to field; settings not saved | Yes |

**Empty State:** All fields show placeholder values from defaults (from Settings model defaults).
**Loading State:** Save button shows spinner while request is in flight.
**Error State:** Toast notification: "Failed to save settings — [error detail]."

**UX Test Notes:** For AC-01, assert the API response contains a masked key and that a subsequent GET returns the masked value. For AC-03, read PAPER_TRADING from the backend's /api/settings endpoint and assert the UI reflects it.

---

## UI Specification

- **UI Paradigm:** Multi-page dashboard with persistent sidebar navigation
- **Primary Device Target:** Desktop (1280px+ viewport minimum)
- **Secondary Device Target:** Not required for Cycle 1 or 2
- **Design System / Component Library:** shadcn/ui + Tailwind CSS
- **Brand Guidelines:** None — use shadcn/ui dark theme defaults
- **Interaction Model:** Real-time (WebSocket-driven for live data) + request-response (REST for actions)
- **Theme:** Dark by default (trading UI convention) — no light mode toggle required
- **Localisation / i18n:** Not required. British English in all UI copy, comments, and docstrings.

---

## Technology Stack

- **Language(s):** Python 3.12+, TypeScript 5.x
- **Backend Framework:** FastAPI (latest stable)
- **Frontend Framework:** React 18 + Vite 5
- **Database:** SQLite (via SQLAlchemy 2.x ORM + Alembic migrations)
- **Key Backend Libraries:**
  - `uvicorn[standard]` — ASGI server
  - `websockets` — WebSocket client for Kraken feeds
  - `httpx` — async HTTP client for Kraken REST
  - `pandas`, `numpy` — data manipulation
  - `ta` — technical indicators (pure Python, no C compilation required — do NOT use `ta-lib`)
  - `anthropic` — Anthropic SDK for Claude AI reasoning
  - `cryptography` — Fernet symmetric encryption for API keys
  - `pydantic-settings` — typed settings management
  - `python-dotenv` — `.env` loading
  - `pytest`, `pytest-asyncio` — testing
- **Key Frontend Libraries:**
  - `react-router-dom` — routing
  - `shadcn/ui` — component library
  - `tailwindcss` — styling
  - `recharts` or `lightweight-charts` — financial charts (prefer `lightweight-charts` for TradingView-style candlesticks)
  - `lucide-react` — icons
  - `axios` — HTTP client
- **Package Manager:** `uv` (Python), `npm` (frontend)

---

## Architecture

Single-machine, local-only deployment. The FastAPI backend runs as a single process using Python's asyncio event loop — there is no message queue or worker process separation in Cycle 1.

```
Browser (localhost:5173)
    │
    ├── REST API calls ──────────────────► FastAPI (localhost:8000)
    └── WebSocket connections ───────────►   │
                                             ├── Trading Engine (asyncio loop)
                                             │     ├── Strategy Engine
                                             │     │     ├── MeanReversionStrategy
                                             │     │     └── RSIReversalStrategy
                                             │     ├── Risk Manager
                                             │     └── Decision Logger
                                             │
                                             ├── Kraken REST Client ──► Kraken REST API
                                             ├── Kraken WS Client ────► Kraken WebSocket
                                             ├── LLM Layer (optional) ► Anthropic API
                                             └── SQLite DB (SQLAlchemy)
```

### Component Breakdown

| Component | Responsibility |
|-----------|---------------|
| `trading_engine.py` | Orchestrates the event loop: receives market data, calls strategies, passes signals to risk manager, executes trades, logs decisions |
| `strategy/mean_reversion.py` | Implements Bollinger Band mean reversion signal logic |
| `strategy/rsi_reversal.py` | Implements RSI overbought reversal signal logic |
| `risk_manager.py` | Enforces position size, concurrent position, daily loss, cooldown, and stop-loss rules before any trade |
| `kraken_client.py` | Authenticates and signs all Kraken REST API calls; handles rate limiting (15 calls/countdown window for private endpoints) |
| `kraken_ws.py` | Maintains Kraken WebSocket connection; falls back to REST polling on disconnect |
| `ai/reasoning.py` | Calls Claude via Anthropic SDK for supplementary trade analysis; bot never waits on this for a trade decision |
| `decision_service.py` | Writes and retrieves Decision records; never blocks trade execution |
| `trade_service.py` | Trade CRUD, P&L calculations, statistics (win rate, Sharpe ratio) |
| `api/websocket.py` | Manages active dashboard WebSocket connections; broadcasts real-time events |
| `config.py` | Loads and validates all settings from `.env` and DB via pydantic-settings |

---

## Security Requirements

- **Authentication:** None — local-only tool, no network exposure beyond localhost
- **Authorisation:** N/A — single user
- **API Key Storage:** Kraken API key/secret and LLM API key encrypted at rest using Fernet symmetric encryption (`cryptography` library). Encryption key auto-generated on first run and stored in a local key file (excluded from git via `.gitignore`). Keys never returned in plaintext via any API response — masked to last 4 characters.
- **Secrets in Transit:** All external API calls (Kraken, Anthropic) use TLS. Internal localhost communication is plain HTTP (acceptable for local-only tool).
- **CORS:** Backend CORS configured to allow only `http://localhost:5173`
- **Rate Limiting:** Kraken private endpoints: max 15 calls per countdown period. Implemented as a token bucket in `kraken_client.py`.
- **Live Trading Gate:** `PAPER_TRADING=true` is the master switch in `.env`. UI toggle cannot override it — the backend enforces this regardless of what the frontend sends.

---

## Deployment & Infrastructure

- **Hosting:** Local machine only — `localhost`
- **Environments:** Single environment (local dev = production for this tool)
- **Backend Start:** `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` (dev) or without `--reload` (stable run)
- **Frontend Start:** `npm run dev` (Vite dev server on port 5173)
- **Containerisation:** `docker-compose.yml` included as optional convenience (not required for Cycle 1 or 2)
- **CI/CD:** Not required
- **Database:** SQLite file at `./kraken_bot.db` — excluded from git
- **Backups:** Not required (local tool; user responsible for their own file backups)

---

## Testing Strategy

- **Unit Tests:** `pytest` + `pytest-asyncio`. Target: **80% coverage on `strategies/`** and **`core/risk_manager.py`**. Use synthetic `pandas` DataFrames — do not call Kraken APIs in unit tests.
- **Integration Tests:** Mock the Kraken REST + WebSocket clients using `pytest` fixtures. Test trading engine orchestration end-to-end against mocked exchange data.
- **E2E / UX Tests:** Playwright against the running Vite dev server (Cycle 2). Scope: all acceptance criteria rows marked `Automatable: Yes` in this document.
- **Kraken Sandbox:** Use manually for exploratory API testing only — not automated.
- **Test Data:** Seed scripts in `backend/tests/fixtures/` providing synthetic OHLC candle sequences for each strategy test case (trend, mean-reversion, and edge cases).
- **Test Framework:** `pytest` with `pytest-asyncio` for async tests. `httpx.AsyncClient` for FastAPI endpoint tests.

---

## Data Management

- **Primary Storage:** SQLite (`kraken_bot.db`) via SQLAlchemy 2.x
- **Migrations:** Alembic. All schema changes via migration scripts in `backend/alembic/versions/`. Never use `Base.metadata.create_all()` in production code.
- **Seed Data:** Not required — DB starts empty; settings initialised on first save.
- **Backups:** User's responsibility; DB is a single file.

---

## External Integrations

| Service | Purpose | Auth Method | Key Usage |
|---------|---------|-------------|-----------|
| Kraken REST API (`api.kraken.com`) | Order placement, account balance, OHLC data | HMAC-SHA512 signed requests | Balance check, AddOrder, CancelOrder, OpenPositions, OHLC, Ticker |
| Kraken WebSocket (`wss://ws.kraken.com`) | Real-time market data (ticker, OHLC, order book) | Public — no auth | Subscribe to `ticker`, `ohlc`, `book` channels |
| Kraken Private WebSocket (`wss://ws-auth.kraken.com`) | Real-time order/position updates | WS token obtained via REST `/0/private/GetWebSocketsToken` | Order status, position changes |
| Anthropic API | Supplementary trade reasoning (optional) | Bearer token (API key) | Single prompt per signal evaluation when AI reasoning enabled |

---

## Scalability & Performance

- **Expected Load:** Single user, single machine. No scalability requirements in Cycle 1 or 2.
- **Frontend Performance:** Vite dev server is sufficient. No bundle size budget required.
- **Caching:** None required — SQLite queries are fast enough for single-user load.
- **WebSocket Throughput:** Dashboard receives at most one update per candle close (1m–4h depending on timeframe) plus tick-level price updates for open positions. No throttling required.
- **Async Requirement:** Trading engine must be fully async — no blocking calls in the asyncio event loop. All Kraken HTTP calls use `httpx.AsyncClient`.

---

## Observability

- **Logging:** Python `logging` module with `LOG_LEVEL` from `.env` (default: `INFO`). Structured log lines to stdout. Format: `[timestamp] [level] [component] message`.
- **Key Log Events:** Bot start/stop, every trade open/close, every risk rejection, kill switch trigger, WebSocket connect/disconnect, LLM call success/failure.
- **Error Tracking:** No external service — log to stderr with full traceback.
- **Monitoring:** None required for local tool.
- **Alerting:** Kill switch event broadcast to dashboard via WebSocket (in-app notification only).

---

## Developer Experience

- **Local Setup:** `cp .env.example .env` → `uv sync` (backend) → `npm install` (frontend) → `uvicorn app.main:app` + `npm run dev`
- **Code Style:** Python — `ruff` for linting and formatting. TypeScript — ESLint + Prettier via Vite defaults.
- **Conventions:**
  - British English in all comments, docstrings, and UI copy
  - Full type hints throughout all Python code
  - `async/await` consistently — no synchronous blocking in the trading engine
  - All API responses use consistent envelope: `{ "success": bool, "data": ..., "error": str | null }`
  - `__init__.py` in all Python packages
  - Frontend handles WebSocket reconnection with exponential backoff
- **Documentation:** Inline docstrings for all public methods. No wiki or external docs required.

---

## Constraints & Compliance

- **Browser Support:** Latest Chrome/Edge/Firefox (desktop only). No legacy browser support.
- **Accessibility:** Not a requirement for this personal tool.
- **Localisation:** British English only. No i18n framework needed.
- **Licensing:** Private project — no public licence required.
- **Regulatory:** Personal trading tool, not a financial product. No GDPR, HIPAA, or MiFID compliance required.
- **Critical Safety Constraints (non-negotiable):**
  1. `paper_trading=true` is the default and must be enforced at the backend, not just the UI
  2. Every trade MUST have a corresponding Decision record — no silent trades
  3. Kill switch runs inside the trading engine — independent of UI state
  4. API keys never stored or returned in plaintext
  5. Rate limiter enforced on all Kraken private endpoint calls

---

## Key Decisions & Rationale

| Decision | Alternatives Considered | Reason Chosen | Confirmed by User |
|----------|------------------------|---------------|-------------------|
| Local-only deployment, no auth | VPS hosting with login | Personal tool for a single user — no exposure needed, eliminates auth complexity | Yes — default accepted |
| SQLite over PostgreSQL | PostgreSQL, Redis | Zero-config, single file, more than sufficient for single-user trade log | Yes — default accepted |
| `ta` library over `ta-lib` | `ta-lib` (C extension) | Pure Python — no C compiler or system dependency needed; simpler setup | Yes — explicitly stated in bootstrap |
| Cycle 1 = backend only, Cycle 2 = frontend | All in one cycle | Backend is independently testable; prevents frontend work blocking on broken engine logic | Yes — default accepted |
| Mock Kraken API in tests | Kraken sandbox | Sandbox is flaky and requires network; mocks are fast and deterministic | Yes — default accepted |
| 80% coverage target on strategies + risk manager | 100% coverage everywhere | High-value components get thorough testing; boilerplate CRUD code doesn't justify the overhead | Yes — default accepted |
| PAPER_TRADING env var overrides UI toggle | UI toggle is authoritative | Prevents accidental live trading when testing; env var is explicit developer intent | Yes — default accepted |
| LLM is advisory only — never blocks trade execution | LLM approves/rejects trades | Latency and availability risk; strategy engine is the authority | Yes — explicitly stated in bootstrap |

---

## Original Requirements Preserved

The following requirements from the bootstrap must not be altered or reinterpreted during task generation:

1. `paper_trading=true` must be the **default mode** — this is a safety requirement
2. Use `ta` library (NOT `ta-lib`) — avoids C compilation dependency
3. Use British English in all comments, docstrings, and UI copy
4. LLM does NOT make trading decisions — it provides supplementary reasoning only
5. Every trade action must have a corresponding Decision record — no silent trades
6. Kill switch must operate independently of the UI (runs in trading engine)
7. API keys encrypted with Fernet — never stored or returned in plaintext
8. Kraken rate limit: 15 private endpoint calls per countdown period — must be enforced in the client
9. On Kraken WebSocket disconnect: fall back to REST polling
10. On LLM unavailability: continue trading without AI reasoning (graceful degradation)
11. Frontend WebSocket reconnection with exponential backoff
12. All API responses use envelope: `{ "success": bool, "data": ..., "error": str | null }`
13. `__init__.py` in all Python packages
14. Dashboard dark-themed by default

---

## Pipeline Handoff Notes

### → Task List Generator

- Generate tasks for **Cycle 1 only** (backend, paper trading, all API endpoints) unless the user explicitly requests Cycle 2 tasks.
- Each task must reference the feature and acceptance criteria row(s) it satisfies (e.g., "implements AC-01 and AC-02 for Feature: Bot Control").
- Do not generate tasks for frontend features (Dashboard, Trade Reasoning, Market Feed, Settings Page) — these are **Cycle 2**.
- Implementation order from the bootstrap is the recommended task sequence: Foundation → Core Trading → API Layer.
- The `docker-compose.yml` is optional infrastructure — include as a low-priority task at the end of Cycle 1.

### → UX Testing Skill

- The **Features & Acceptance Criteria** section above is the primary input. Consume each feature block in order.
- **Cycle 1 scope (API tests):** Bot Control, Paper Trading Mode, Mean Reversion Strategy, RSI Reversal Strategy, Risk Manager, Decision Logging.
- **Cycle 2 scope (UI tests):** Dashboard Page, Trade Reasoning Page, Market Feed Page, Settings Page.
- Only execute tests for rows marked **Automatable: Yes**. The one **Partial** row (Settings AC-04 — hot reload) requires manual verification.
- Use the **UX Test Notes** field in each feature block for fixture requirements and mock setup.
- Report results mapped to AC row number (e.g., "AC-02 PASS", "AC-03 FAIL — error message not displayed").
- For Cycle 1 API tests: run against `uvicorn` started in test mode with a temporary in-memory SQLite DB.
- For Cycle 2 UI tests: run against the full stack (`uvicorn` + `vite dev`) with a seeded SQLite DB.
