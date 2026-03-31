# kraken-short-bot — Cycle 2 Task Plan (Frontend)

> Generated 2026-03-18. Covers React dashboard only. Backend (Cycle 1) is complete.

---

## Stack

- React 18 + Vite 5 + TypeScript 5.x
- shadcn/ui + Tailwind CSS (dark theme, no toggle)
- react-router-dom v6
- lightweight-charts (TradingView-style candlesticks)
- lucide-react (icons)
- axios (HTTP client)
- npm (package manager)
- Desktop only (1280px+ min)
- British English everywhere

## State Management: React Context (no Zustand)

- `WebSocketContext` — app-wide WS connection + subscribe(type, callback) pattern
- `useBotStatus` — REST initial fetch + BOT_STATUS WS messages (used in header, all pages)
- All other state is colocated via hooks per page

## WebSocket Reconnection

Exponential backoff: 1s → 2s → 4s → 8s → 16s → 30s cap. Ping keep-alive every 30s.

---

## Project Structure

```
frontend/
├── index.html
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tailwind.config.ts
├── components.json
└── src/
    ├── main.tsx
    ├── App.tsx
    ├── globals.css
    ├── lib/
    │   ├── api.ts
    │   ├── ws.ts
    │   ├── utils.ts
    │   ├── constants.ts
    │   └── indicators.ts
    ├── types/
    │   ├── api.ts
    │   ├── bot.ts
    │   ├── trade.ts
    │   ├── decision.ts
    │   ├── settings.ts
    │   ├── market.ts
    │   └── ws.ts
    ├── hooks/
    │   ├── use-bot-status.ts
    │   ├── use-websocket.ts
    │   ├── use-positions.ts
    │   ├── use-pnl.ts
    │   ├── use-trades.ts
    │   ├── use-decisions.ts
    │   ├── use-settings.ts
    │   ├── use-market-data.ts
    │   └── use-kill-switch.ts
    ├── context/
    │   └── websocket-context.tsx
    ├── components/
    │   ├── ui/           (shadcn primitives)
    │   ├── layout/
    │   ├── shared/
    │   ├── dashboard/
    │   ├── reasoning/
    │   ├── market/
    │   └── settings/
    └── pages/
        ├── dashboard-page.tsx
        ├── reasoning-page.tsx
        ├── market-page.tsx
        └── settings-page.tsx
```

---

## Phase 1: Scaffold

### F-01 — Initialise Vite + React + TypeScript project
- **Complexity:** S
- **Dependencies:** None
- **Files:** `frontend/package.json`, `vite.config.ts`, `tsconfig.json`, `index.html`, `src/main.tsx`, `src/vite-env.d.ts`
- **Notes:**
  - Run from `C:/Users/LuukSengers/CCProjects/tradingbot`: `npm create vite@latest frontend -- --template react-ts`
  - `vite.config.ts` must proxy `/api` → `http://localhost:8000` and `/ws` → `ws://localhost:8000` (with `ws: true`)
  - No code changes beyond scaffold + proxy config

### F-02 — Configure Tailwind CSS + shadcn/ui
- **Complexity:** S
- **Dependencies:** F-01
- **Files:** `tailwind.config.ts`, `postcss.config.js`, `src/globals.css`, `components.json`
- **Notes:**
  - `npm install -D tailwindcss postcss autoprefixer && npx tailwindcss init -p`
  - `npx shadcn-ui@latest init` — style: "New York", colour: slate, CSS variables: yes, dark mode: class
  - `index.html` `<html>` tag must have `class="dark"` (permanent dark theme)
  - Import `globals.css` in `main.tsx`

### F-03 — Install remaining dependencies
- **Complexity:** S
- **Dependencies:** F-01
- **Files:** `frontend/package.json`
- **Notes:** `npm install react-router-dom axios lightweight-charts lucide-react`

### F-04 — Add shadcn/ui primitives
- **Complexity:** S
- **Dependencies:** F-02
- **Files:** `src/components/ui/*.tsx`
- **Notes:** `npx shadcn-ui@latest add button card badge table skeleton select input label switch tooltip dialog alert separator progress toast` — all auto-generated, no manual edits

---

## Phase 2: Core Infrastructure

### F-05 — TypeScript types
- **Complexity:** M
- **Dependencies:** F-01
- **Files:** `src/types/api.ts`, `src/types/bot.ts`, `src/types/trade.ts`, `src/types/decision.ts`, `src/types/settings.ts`, `src/types/market.ts`, `src/types/ws.ts`
- **Notes:**
  - `ApiResponse<T>`: `{ success: boolean; data: T | null; error: string | null }`
  - `WsMessageType` enum: `POSITION_UPDATE`, `PNL_TICK`, `KILL_SWITCH`, `BOT_STATUS`, `DECISION_NEW`, `ERROR`
  - WS message: `{ type: WsMessageType; data: unknown }`
  - `OhlcCandle`: `{ time: number; open: number; high: number; low: number; close: number; volume: number }`
  - `BotStatus`: `{ active: boolean; uptime_seconds: number | null; active_pairs: string[]; paper_trading: boolean; open_positions: number }`
  - `SettingsResponse.active_pairs` is a string (comma-separated) — split/join on display/submit
  - Mirror all fields from `backend/app/schemas/`

### F-06 — Axios API client
- **Complexity:** S
- **Dependencies:** F-03, F-05
- **Files:** `src/lib/api.ts`, `src/lib/constants.ts`
- **Notes:**
  - Axios instance with `baseURL: '/api'` (Vite proxies to backend)
  - Response interceptor: unwraps `ApiResponse` envelope — if `success===false`, throw `Error(response.data.error)`
  - Export typed helpers: `apiGet<T>(url)`, `apiPost<T>(url, data?)`, `apiPut<T>(url, data)`
  - `constants.ts`: `WS_URL = 'ws://localhost:8000/ws/dashboard'`, action colour map, default pairs list

### F-07 — ReconnectingWebSocket class
- **Complexity:** M
- **Dependencies:** F-05
- **Files:** `src/lib/ws.ts`
- **Notes:**
  - Framework-agnostic class (no React imports)
  - `connect()`, `close()`, callbacks `onMessage(msg: WsMessage)`, `onStatusChange(status: WsConnectionStatus)`
  - Backoff: `Math.min(1000 * 2^retryCount, 30000)`. Reset on successful connect.
  - Ping: `setInterval(() => socket.send('ping'), 30000)` to detect silent disconnects
  - On unmount (`close()`), use code 1000 and do not reschedule reconnect

### F-08 — WebSocketContext
- **Complexity:** M
- **Dependencies:** F-07
- **Files:** `src/context/websocket-context.tsx`
- **Notes:**
  - Creates `ReconnectingWebSocket` on mount, disposes on unmount
  - Context value: `{ status: WsConnectionStatus; lastMessage: WsMessage | null; subscribe(type, callback): () => void }`
  - `subscribe` uses a `useRef` map of `WsMessageType → Set<callback>`. Dispatches to matching callbacks on each message. Individual hooks don't re-render unrelated consumers.

### F-09 — Utilities
- **Complexity:** S
- **Dependencies:** F-02
- **Files:** `src/lib/utils.ts`
- **Notes:**
  - `cn(...inputs)` — shadcn standard: `twMerge(clsx(inputs))`
  - `formatCurrency(n: number): string` — e.g. "$1,234.56"
  - `formatPercentage(n: number, sign = true): string` — e.g. "+2.34%"
  - `formatUptime(seconds: number): string` — e.g. "2h 15m"
  - `formatTimestamp(iso: string): string` — British format: "18 Mar 2026, 14:32"

### F-10 — useBotStatus hook
- **Complexity:** M
- **Dependencies:** F-06, F-08
- **Files:** `src/hooks/use-bot-status.ts`
- **Notes:**
  - Fetch `GET /api/bot/status` on mount for initial state
  - Subscribe to `BOT_STATUS` WS messages to update state in real-time
  - Returns: `{ botStatus, isLoading, error, refetch, startBot, stopBot, emergencyStopBot }`
  - `startBot/stopBot/emergencyStopBot` call respective POST endpoints and then refetch status

### F-11 — useWebSocket hook
- **Complexity:** S
- **Dependencies:** F-08
- **Files:** `src/hooks/use-websocket.ts`
- **Notes:** Thin wrapper: `useContext(WebSocketContext)`. Throws if used outside provider.

### F-12 — All data hooks
- **Complexity:** L
- **Dependencies:** F-06, F-08
- **Files:** `src/hooks/use-positions.ts`, `src/hooks/use-pnl.ts`, `src/hooks/use-trades.ts`, `src/hooks/use-decisions.ts`, `src/hooks/use-settings.ts`, `src/hooks/use-market-data.ts`, `src/hooks/use-kill-switch.ts`
- **Notes:**
  - `usePositions`: subscribe to `POSITION_UPDATE`, maintain `positions` array
  - `usePnl`: subscribe to `PNL_TICK`, maintain `{ realised, unrealised }`
  - `useKillSwitch`: subscribe to `KILL_SWITCH`, maintain `{ triggered, reason }`
  - `useTrades(params)`: `GET /api/trades` with filters, paginated. Optional `refetchInterval`.
  - `useDecisions(params)`: `GET /api/decisions` with filters, paginated
  - `useSettings`: GET on mount; `saveSettings(update)` → PUT; `testConnection()` → POST test-connection
  - `useMarketData`: `getOhlc(pair, interval)`, `getOrderbook(pair)`, `getTicker(pair)` — all lazy (called explicitly, not on mount)
  - All return `{ data, isLoading, error, refetch }`

---

## Phase 3: Layout and Shared Components

### F-13 — AppLayout + Sidebar
- **Complexity:** M
- **Dependencies:** F-04, F-09
- **Files:** `src/components/layout/app-layout.tsx`, `src/components/layout/sidebar.tsx`
- **Notes:**
  - Fixed 240px sidebar + scrollable main area
  - Sidebar nav links: Dashboard (`LayoutDashboard`), Reasoning (`Brain`), Market (`CandlestickChart`), Settings (`Settings`) — all lucide icons
  - Active route highlight via `useLocation()`
  - Sidebar footer: bot status pill from `useBotStatus`
  - Main area: `<Header />` → `<ConnectionBanner />` → `<KillSwitchAlert />` → `<Outlet />`

### F-14 — Header with bot controls
- **Complexity:** M
- **Dependencies:** F-04, F-10
- **Files:** `src/components/layout/header.tsx`
- **Notes:**
  - Page title (from route), bot status indicator, formatted uptime counter
  - "Start" (green, when stopped), "Stop" (amber, when running), "Emergency Stop" (red, when running)
  - Stop and Emergency Stop open `ConfirmDialog` before executing
  - `PAPER` badge when `paper_trading === true`
  - Spinner + disabled state during API calls

### F-15 — StatusIndicator
- **Complexity:** S
- **Dependencies:** F-04
- **Files:** `src/components/shared/status-indicator.tsx`
- **Notes:** Props: `status: 'running' | 'stopped' | 'error'`, optional `label`. Coloured dot (10px circle, green/red/amber). CSS pulse animation on green.

### F-16 — EmptyState
- **Complexity:** S
- **Dependencies:** F-04
- **Files:** `src/components/shared/empty-state.tsx`
- **Notes:** Props: `icon: LucideIcon`, `title`, `description?`, `action?: { label, onClick }`. Centred layout.

### F-17 — ErrorBanner
- **Complexity:** S
- **Dependencies:** F-04
- **Files:** `src/components/shared/error-banner.tsx`
- **Notes:** Props: `message`, `onDismiss?`. Uses shadcn Alert "destructive". Auto-dismisses after 10s.

### F-18 — ConnectionBanner
- **Complexity:** S
- **Dependencies:** F-04, F-11
- **Files:** `src/components/shared/connection-banner.tsx`
- **Notes:** Reads WS status. Slim amber/red bar when `reconnecting` or `disconnected`: "Live updates paused — reconnecting..." with spinner. Hidden when connected.

### F-19 — KillSwitchAlert
- **Complexity:** S
- **Dependencies:** F-04, F-12
- **Files:** `src/components/shared/kill-switch-alert.tsx`
- **Notes:** Full-width red alert: "Kill switch triggered — bot stopped automatically. Reason: {reason}". Local dismiss button. Only renders when triggered.

### F-20 — ConfirmDialog + PaginationControls
- **Complexity:** S
- **Dependencies:** F-04
- **Files:** `src/components/shared/confirm-dialog.tsx`, `src/components/shared/pagination-controls.tsx`
- **Notes:**
  - `ConfirmDialog`: wraps shadcn Dialog. Props: `open`, `onConfirm`, `onCancel`, `title`, `description`, `confirmLabel`, `variant: 'default' | 'destructive'`
  - `PaginationControls`: props `page`, `totalPages`, `onPageChange`. Previous/Next + "Page X of Y". Disabled at boundaries.

---

## Phase 4: Pages

### F-21 — React Router setup
- **Complexity:** S
- **Dependencies:** F-13
- **Files:** `src/App.tsx`, `src/main.tsx`
- **Notes:**
  - `createBrowserRouter` with layout route (`AppLayout`) wrapping all four page routes
  - `WebSocketProvider` wraps `RouterProvider` in `main.tsx`
  - Routes: `/` → `DashboardPage`, `/reasoning` → `ReasoningPage`, `/market` → `MarketPage`, `/settings` → `SettingsPage`

### F-22 — Dashboard page
- **Complexity:** L
- **Dependencies:** F-12, F-13, F-14, F-16
- **Files:** `src/pages/dashboard-page.tsx`, `src/components/dashboard/positions-table.tsx`, `src/components/dashboard/recent-trades-table.tsx`, `src/components/dashboard/daily-pnl-card.tsx`
- **Notes:**
  - **PositionsTable**: `usePositions()`. Columns: Pair, Strategy, Entry Price, Current Price, Unrealised P&L (green if >0, red if <0), Duration. Empty: "No open positions." Loading: 3 skeleton rows.
  - **RecentTradesTable**: `useTrades({ status: 'closed', per_page: 10 })`. Columns: Pair, Strategy, Entry, Exit, P&L, P&L %, Closed At. Empty: "No completed trades yet."
  - **DailyPnlCard**: `usePnl()`. Realised + unrealised + combined total. Shows "$0.00" when null.
  - Layout: top row has positions table (flex-grow) and P&L card. Recent trades full width below.

### F-23 — Trade Reasoning page
- **Complexity:** L
- **Dependencies:** F-12, F-16, F-20
- **Files:** `src/pages/reasoning-page.tsx`, `src/components/reasoning/decision-card.tsx`, `src/components/reasoning/decision-filters.tsx`, `src/components/reasoning/ai-analysis-section.tsx`
- **Notes:**
  - **DecisionFilters**: three Select dropdowns (Strategy, Pair, Action). Filter change resets to page 1 and refetches.
  - **DecisionCard**: Card with action Badge (colour-coded), confidence Progress bar, indicators key-value table, reasoning text, timestamp. Expandable AI analysis section (toggle button).
  - **AiAnalysisSection**: collapsible via `useState`. Slightly different background. Only rendered if `ai_analysis` non-null.
  - **Page**: `useDecisions`, filter bar, vertical card list (newest first), `PaginationControls`.
  - Empty state: "No trade decisions yet. Start the bot to begin."

### F-24 — Market page — chart
- **Complexity:** L
- **Dependencies:** F-12, F-05
- **Files:** `src/pages/market-page.tsx`, `src/components/market/pair-selector.tsx`, `src/components/market/candlestick-chart.tsx`, `src/components/market/rsi-panel.tsx`
- **Notes:**
  - **PairSelector**: shadcn Select. Options from `useSettings().data.active_pairs` (split by comma) or fallback to constants default pairs. Default to first pair.
  - **CandlestickChart**: `createChart()` in `useRef` div. Candlestick series from OHLC. Two line series for BB upper/lower (calculated client-side using `indicators.ts`). Dark theme: background `#0f172a`, text `#94a3b8`, grid `#1e293b`. `ResizeObserver` for responsive width.
  - **RsiPanel**: separate chart instance (~150px height). Single RSI line. Horizontal price lines at 70 (dashed red) and 50 (dashed slate).
  - RSI + BB calculated via `src/lib/indicators.ts` from OHLC close prices

### F-25 — Market page — markers + order book
- **Complexity:** M
- **Dependencies:** F-24, F-12
- **Files:** `src/components/market/trade-markers.tsx`, `src/components/market/order-book-widget.tsx`
- **Notes:**
  - **TradeMarkers**: `useTrades({ pair, per_page: 50 })`. `series.setMarkers()` with green ▲ at entry timestamps, red ▼ at exit timestamps. Timestamps parsed from ISO 8601 to Unix seconds.
  - **OrderBookWidget**: `useMarketData().getOrderbook(pair)`. Two-column layout: bids (green) left, asks (red) right. Top 10 each. Auto-refresh every 10s.

### F-26 — Settings page
- **Complexity:** L
- **Dependencies:** F-12, F-04, F-17
- **Files:** `src/pages/settings-page.tsx`, `src/components/settings/api-keys-section.tsx`, `src/components/settings/risk-params-section.tsx`, `src/components/settings/strategy-params-section.tsx`, `src/components/settings/pairs-section.tsx`
- **Notes:**
  - Scrollable form, sections separated by `Separator`. Sticky "Save" button at bottom.
  - **ApiKeysSection**: masked password inputs, toggle show/hide. Only send field in PUT if user has typed (dirty tracking). "Test Connection" button → success toast or inline error.
  - **RiskParamsSection**: number inputs for all 5 risk params. Inline validation matching backend rules.
  - **StrategyParamsSection**: 6 strategy param inputs. Same validation pattern.
  - **PairsSection**: text input for comma-separated pairs. AI toggle. Live trading toggle: disabled + Tooltip "Set PAPER_TRADING=false in .env to enable live trading" when `paper_trading === true`.
  - Save: collect dirty fields → PUT /api/settings. Success toast. 422 → inline errors. Error → error toast. Spinner during request.

### F-27 — Wire routing + full navigation
- **Complexity:** S
- **Dependencies:** F-21 through F-26
- **Files:** `src/App.tsx`
- **Notes:** Verify all four pages render, sidebar highlights active route, header shows correct title. Integration verification, minimal new code.

### F-28 — Live DECISION_NEW WebSocket updates on Reasoning page
- **Complexity:** S
- **Dependencies:** F-23, F-08
- **Files:** `src/hooks/use-decisions.ts` (update)
- **Notes:** When on page 1 with no active filters, subscribe to `DECISION_NEW` and prepend to list. If filtered or on page > 1, show "New decisions available — click to refresh" banner instead.

---

## Phase 5: Polish

### F-29 — Dark theme CSS refinements
- **Complexity:** S
- **Dependencies:** F-22 through F-26
- **Files:** `src/globals.css`
- **Notes:** Background slate-950 (`#0f172a`), cards slate-900, borders slate-800. Profit green `#22c55e`, loss red `#ef4444`, warning amber `#f59e0b`.

### F-30 — Toast notifications for all user actions
- **Complexity:** S
- **Dependencies:** F-04, F-22 through F-26
- **Files:** All page files (minor updates)
- **Notes:** `useToast`. Success: bot start/stop/emergency stop, settings saved, connection test passed. Error: all API failures, connection test failed. 5-second auto-dismiss.

### F-31 — Client-side indicator calculations
- **Complexity:** M
- **Dependencies:** F-05
- **Files:** `src/lib/indicators.ts`
- **Notes:**
  - `calculateRSI(closes: number[], period: number): number[]` — Wilder RSI formula
  - `calculateBollingerBands(closes: number[], period: number, stdDev: number): { upper: number[]; middle: number[]; lower: number[] }` — SMA-based BB
  - Under 60 lines. No external TA library.

### F-32 — Loading skeletons
- **Complexity:** S
- **Dependencies:** F-04
- **Files:** All page files (minor updates), `src/components/shared/loading-skeleton.tsx`
- **Notes:** `variant: 'table-row' | 'card' | 'chart'`, `count: number`. Apply to: Dashboard (3 table rows), Reasoning (3 cards), Market (chart + orderbook), Settings (form skeleton).

### F-33 — ESLint + Prettier
- **Complexity:** S
- **Dependencies:** F-01
- **Files:** `.eslintrc.cjs`, `.prettierrc`
- **Notes:** Extend `eslint:recommended`, `@typescript-eslint/recommended`, `react-hooks/recommended`. Prettier: `singleQuote: true`, `trailingComma: 'all'`, `printWidth: 100`. Add `lint` and `format` scripts.

---

## Parallelisation Map

```
F-01 → F-02 → F-04
     ↘ F-03
     ↘ F-05, F-07, F-09, F-33 (parallel after F-01)

F-02+F-04 → F-08 (needs F-07)
F-03+F-05 → F-06
F-07 → F-08
F-08 → F-10, F-11, F-12 (parallel)
F-02 → F-09

After F-04: F-15, F-16, F-17, F-20 (all parallel)
After F-08+F-10: F-13, F-14
After F-12+F-13: F-18, F-19

After Phase 2+3 complete:
F-21 → F-22, F-23, F-24+F-25, F-26 (all 4 pages parallel)

After pages: F-27 → F-28, F-29, F-30, F-31, F-32 (parallel)
```

---

## Key Risks

| # | Risk | Mitigation |
|---|------|------------|
| R-1 | OHLC column names from backend may not match `time/open/high/low/close/volume` | Add normalisation in `use-market-data.ts`; inspect actual backend response |
| R-2 | WS payload shapes not formally typed on backend | Types in F-05 serve as contract; adapt hooks if shapes differ |
| R-3 | BB/RSI calculated client-side (duplicated logic) | Acceptable for Cycle 2; use settings params for same calculation |
| R-4 | `active_pairs` is comma-separated string, not array | Split on read, join on write in `pairs-section.tsx` |
