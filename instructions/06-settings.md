# Settings

## Overview

The Settings page configures global application behaviour including API credentials, default risk parameters, default strategy parameters, active trading pairs, and display preferences.

Note: Individual bots have their own per-bot settings that override these defaults when running.

## API Key Configuration

### Kraken API Key and Secret

Enter your Kraken API credentials to allow the bot to place and manage orders.

To create a Kraken API key:
1. Log in to your Kraken account at kraken.com.
2. Go to **Settings > API**.
3. Click **Create API key**.
4. Enable the permissions: **Query Funds**, **Query Open Orders & Trades**, **Create & Modify Orders**, **Cancel/Close Orders**.
5. Copy the key and secret into the corresponding fields here.

Keep your API secret confidential. Never share it or commit it to source control.

### Anthropic API Key

Required for the AI reasoning feature. This allows the bot to use Claude to analyse market conditions and generate human-readable explanations for trading decisions.

To obtain an Anthropic API key, sign up at console.anthropic.com.

### Testing the Connection

After entering your API keys, click **Test Connection**. The application will make a test call to the Kraken API to verify the credentials are valid and have the required permissions.

A green success message confirms the connection is working. A red error message indicates the credentials are invalid or lack sufficient permissions.

## Currency Preference

Under **Display Preferences**, you can select your preferred display currency:

- **USD** — all monetary values are shown in US Dollars (default)
- **EUR** — all monetary values are converted and shown in Euros using a live exchange rate

The exchange rate is fetched automatically every 60 seconds. Changing the currency takes effect immediately across all pages.

## Global vs Per-Bot Settings

Settings configured here act as application-level defaults. Each individual bot configured on the Bots page uses its own dedicated risk and strategy parameters, which take full precedence over these global values.

The global risk and strategy parameters in Settings are primarily used when the legacy single-bot mode is active and for reference purposes.

## Risk Parameters

Default risk parameters applied to legacy single-bot mode:

| Parameter | Description |
|-----------|-------------|
| Max Position % | Maximum percentage of equity in a single position |
| Stop Loss % | Default stop loss percentage |
| Max Open Positions | Maximum number of simultaneously open positions |
| Max Daily Loss % | Bot pauses trading if this daily loss threshold is reached |
| Cooldown Minutes | Minimum time between consecutive trades on the same pair |

## Strategy Parameters

Default strategy parameters:

| Parameter | Description |
|-----------|-------------|
| BB Period | Bollinger Band calculation period |
| BB Std Dev | Bollinger Band standard deviation multiplier |
| RSI Period | RSI calculation period |
| RSI Overbought | RSI level considered overbought |
| RSI Neutral | RSI neutral midpoint |
| Volume Multiplier | Minimum volume increase required to confirm a signal |

## Saving Settings

After making changes, click **Save Settings** at the bottom of the page. Only modified fields are sent to the backend — unchanged fields are left untouched.
