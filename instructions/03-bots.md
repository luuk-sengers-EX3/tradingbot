# Bots

## Overview

The Bots page lets you create, configure, start, stop, and delete trading bots. Each bot operates independently with its own strategy, risk parameters, and trading pair.

## Creating a New Bot

1. Navigate to **Bots** in the sidebar.
2. Click the **Create Bot** button in the top-right corner.
3. Fill in the bot configuration form (see sections below).
4. Click **Create Bot** to save.

The new bot will appear in the list in an inactive state.

## Bot Configuration

### General

- **Bot Name** — a display name to identify this bot (required).
- **Trading Pair** — the market to trade, e.g. `XBT/USD` or `ETH/USD`.
- **Strategy** — choose between:
  - `Mean Reversion` — trades based on price returning to the mean using Bollinger Bands.
  - `RSI Reversal` — trades based on RSI oversold/overbought signals.

### Risk Parameters

| Parameter | Description |
|-----------|-------------|
| Initial Equity | Starting capital for this bot (in USD) |
| Max Position Size | Maximum dollar value of a single position |
| Stop Loss % | Position is closed automatically at this loss percentage |
| Take Profit % | Position is closed automatically at this profit percentage |
| Max Daily Loss | Bot stops trading for the day if total daily loss exceeds this amount |
| Volume Threshold | Minimum volume multiplier required before entering a trade |

### Strategy Parameters

| Parameter | Description |
|-----------|-------------|
| RSI Period | Number of candles used to calculate RSI |
| RSI Oversold | RSI value below which the bot may enter a long/short reversal |
| RSI Overbought | RSI value above which the bot may enter a short/long reversal |
| BB Period | Number of candles used to calculate Bollinger Bands |
| BB Std Dev | Standard deviation multiplier for Bollinger Band width |

## Paper Trading vs Live Trading

Each bot has a **Paper Trading** toggle:

- **Paper Trading enabled** — trades are simulated; no real money is used. Recommended for testing.
- **Paper Trading disabled** — trades are executed on the live Kraken exchange using your API key.

You can toggle paper trading per-bot without stopping it. The change takes effect on the next trade cycle.

## Starting and Stopping Bots

- Click the **Start** button on a bot row to activate it. The bot status will change to **Active** (green badge).
- Click the **Stop** button to deactivate a bot. Any open positions managed by that bot remain open and must be closed manually.

The sidebar bot list updates automatically to reflect each bot's current status.

## Editing a Bot

Click the **Edit** button (pencil icon) on any bot row to open the edit dialog. All parameters can be changed. Edits take effect on the next trading cycle — no restart is required.

## Deleting a Bot

Click the **Delete** button (trash icon) on a bot row. You will be prompted to confirm. Deleting a bot does not automatically close its open positions.

## Multi-Bot Setup

You can run multiple bots simultaneously. Useful patterns include:

- One bot per trading pair
- Different strategies on the same pair to compare performance
- A paper trading bot alongside a live bot to validate strategy changes before deploying them
