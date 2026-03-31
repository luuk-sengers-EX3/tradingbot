# Dashboard

## Overview

The Dashboard is the main monitoring view for your trading bots. It shows live data including open positions, recent trades, daily P&L, and bot status.

## Layout

The dashboard is divided into several sections arranged in a card-based grid layout.

## Open Positions Table

The open positions table shows all trades that are currently active. Each row displays:

- **Pair** — the trading pair (e.g. XBT/USD)
- **Side** — short or long
- **Entry Price** — the price at which the position was opened
- **Current Price** — the latest market price
- **P&L** — unrealised profit or loss for this position
- **Opened At** — timestamp of when the trade was entered

Positions are colour-coded: green indicates a profitable position and red indicates a losing one.

## Recent Trades Table

Below the open positions is a table of recently closed trades. It shows:

- **Pair** and **Strategy** used
- **Entry** and **Exit** prices
- **P&L** — realised profit or loss
- **Closed At** — when the trade was closed

## Daily P&L Card

The Daily P&L card shows the aggregated profit or loss for the current calendar day. It includes:

- Total realised P&L
- Number of trades today
- Win rate for today

The value is shown in your preferred currency (configurable in Settings).

## Bot Status Indicator

The bottom of the sidebar shows the overall bot status:

- **Running** (green) — at least one bot is active
- **Stopped** (red) — no bots are currently running

## Kill Switch

A kill switch button is available on the Dashboard to immediately stop all active bots and close all open positions. Use this in emergency situations. You will be prompted to confirm before the action is executed.
