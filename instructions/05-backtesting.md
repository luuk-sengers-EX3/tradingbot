# Backtesting

## Overview

The Backtest page lets you evaluate a bot's strategy against historical market data before running it live. This helps you understand expected performance and tune parameters without risking capital.

## Selecting a Bot to Backtest

Use the **Bot** dropdown to choose which bot's configuration to test. The backtest uses all of that bot's current parameters (strategy, RSI settings, Bollinger Band settings, risk limits, etc.).

If you want to test a variation of a strategy, create a separate bot with different parameters and backtest that instead.

## Setting the Date Range

- **Start Date** — the earliest date of historical data to use. Use the date input or type `YYYY-MM-DD` format.
- **End Date** — the latest date of historical data to use. Typically set to today or a recent past date.

A longer date range gives more trades and more statistically significant results, but takes longer to compute. A 90-day window is a good starting point.

## Candle Interval

Choose the granularity of candle data used in the simulation:

| Interval | Use case |
|----------|----------|
| 15 minutes | Short-term, high-frequency strategies |
| 1 hour | General-purpose medium-term strategies |
| 4 hours | Swing trading strategies |
| 1 day | Long-term trend strategies |

The interval should match how you intend to run the bot live for the most accurate results.

## Running the Backtest

Click **Run Backtest**. The backend fetches historical OHLC data from Kraken and simulates the strategy. This may take a few seconds depending on the date range and interval.

## Reading Results

### Total Trades

The number of trades the strategy would have executed in the given period. Very few trades may indicate the strategy is too conservative; extremely high numbers may indicate overtrading.

### Win Rate

The percentage of trades that were profitable. A win rate above 50% is generally favourable, but must be interpreted alongside P&L — a strategy with a 40% win rate can still be profitable if winning trades are significantly larger than losing ones.

### Total P&L

The net profit or loss across all simulated trades, in USD. This does not account for exchange fees unless the backend includes them in simulation.

### Max Drawdown

The largest peak-to-trough decline in the equity curve during the backtest period, expressed as a percentage. Lower is better. A max drawdown above 20% is generally considered high risk.

### Sharpe Ratio

A risk-adjusted performance metric. A Sharpe ratio above 1.0 is considered acceptable; above 2.0 is good. Negative values indicate the strategy underperforms a risk-free return.

## Equity Curve

The equity curve shows how the starting capital would have grown (or shrunk) over the backtest period. A smooth upward slope is ideal. Steep drops indicate periods of significant drawdown.

The preview shows the first and last few equity values. Click on a previous backtest row to reload its full results.

## Previous Backtests

All backtest runs are saved and listed at the bottom of the page. Click any row to reload those results in the results panel. Each row shows:

- Pair and strategy
- Run date
- Total trades, win rate, and P&L summary
