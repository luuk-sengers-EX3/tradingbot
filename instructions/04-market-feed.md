# Market Feed

## Overview

The Market Feed page provides a live view of price data for your selected trading pair. It combines a candlestick chart, RSI indicator panel, and order book widget.

## Pair Selection

Use the dropdown in the top-right of the page to switch between trading pairs. The chart and all panels update immediately when a new pair is selected.

## Candlestick Chart

The main chart shows OHLC (Open, High, Low, Close) candlestick data:

- **Green candles** — price closed higher than it opened (bullish)
- **Red candles** — price closed lower than it opened (bearish)

Hover over any candle to see exact OHLC values and the timestamp.

## Chart Intervals

Select the candle interval using the interval buttons above the chart:

| Interval | Label |
|----------|-------|
| 15 minutes | 15m |
| 1 hour | 1h |
| 4 hours | 4h |
| 1 day | 1d |

The number of candles shown adjusts based on the selected interval to give a consistent time window.

## RSI Indicator Panel

Below the candlestick chart, the RSI (Relative Strength Index) panel shows the RSI value over time.

- **RSI above 70** — overbought zone (shown with a red dashed line). A short strategy may look for entries here.
- **RSI below 30** — oversold zone (shown with a green dashed line). A reversal may be expected.
- **RSI between 30 and 70** — neutral zone.

The RSI period used in this display matches the `RSI Period` setting configured in Settings or per-bot.

## Order Book Widget

The order book shows current live bid and ask orders from the Kraken exchange:

- **Bids** (green) — buy orders, shown in descending price order
- **Asks** (red) — sell orders, shown in ascending price order

The spread (difference between the best ask and best bid) is displayed between the two sides.

The order book updates in real time via the WebSocket connection to the backend.
