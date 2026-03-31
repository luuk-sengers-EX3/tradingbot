"""Kraken WebSocket v2 client with automatic reconnection and REST fallback."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable
from typing import Any

import websockets

from app.exchange.kraken_client import KrakenClient

logger = logging.getLogger(__name__)

WS_URL = "wss://ws.kraken.com/v2"
MAX_BACKOFF = 30.0
MAX_RECONNECT_BEFORE_FALLBACK = 3


class KrakenWebSocket:
    """Subscribes to Kraken WebSocket v2 for real-time OHLC and ticker data.

    Falls back to REST polling after repeated connection failures.
    """

    def __init__(
        self,
        pairs: list[str],
        interval: int,
        on_candle: Callable[[str, dict[str, Any]], Any],
        on_ticker: Callable[[str, dict[str, Any]], Any],
        rest_client: KrakenClient,
    ) -> None:
        self._pairs = pairs
        self._interval = interval
        self._on_candle = on_candle
        self._on_ticker = on_ticker
        self._rest_client = rest_client

        self._connected = False
        self._fallback_mode = False
        self._reconnect_attempts = 0
        self._ws: Any = None
        self._task: asyncio.Task | None = None  # type: ignore[type-arg]
        self._stop_event = asyncio.Event()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def connect(self) -> None:
        """Connect to the Kraken WebSocket and start receiving data."""
        self._stop_event.clear()
        self._task = asyncio.create_task(self._connection_loop())

    async def disconnect(self) -> None:
        """Gracefully close the WebSocket connection."""
        self._stop_event.set()
        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        self._connected = False
        logger.info("WebSocket disconnected.")

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    async def _connection_loop(self) -> None:
        """Main loop that maintains the WebSocket connection or falls back to REST."""
        while not self._stop_event.is_set():
            if self._fallback_mode:
                await self._rest_polling_loop()
                return

            try:
                async with websockets.connect(WS_URL) as ws:
                    self._ws = ws
                    self._connected = True
                    self._reconnect_attempts = 0
                    logger.info("WebSocket connected to %s.", WS_URL)

                    await self._subscribe(ws)
                    await self._receive_loop(ws)

            except (websockets.ConnectionClosed, ConnectionError, OSError) as exc:
                self._connected = False
                self._reconnect_attempts += 1
                logger.warning(
                    "WebSocket connection lost (attempt %d): %s",
                    self._reconnect_attempts,
                    exc,
                )

                if self._reconnect_attempts >= MAX_RECONNECT_BEFORE_FALLBACK:
                    logger.error(
                        "Max reconnect attempts reached — switching to REST fallback mode."
                    )
                    self._fallback_mode = True
                    continue

                backoff = min(2 ** (self._reconnect_attempts - 1), MAX_BACKOFF)
                logger.info("Reconnecting in %.1f seconds...", backoff)
                await asyncio.sleep(backoff)

            except asyncio.CancelledError:
                return
            except Exception as exc:
                logger.error("Unexpected WebSocket error: %s", exc)
                self._connected = False
                await asyncio.sleep(1.0)

    async def _subscribe(self, ws: Any) -> None:
        """Send subscription messages for OHLC and ticker channels."""
        ohlc_sub = {
            "method": "subscribe",
            "params": {
                "channel": "ohlc",
                "symbol": self._pairs,
                "interval": self._interval,
            },
        }
        ticker_sub = {
            "method": "subscribe",
            "params": {
                "channel": "ticker",
                "symbol": self._pairs,
            },
        }
        await ws.send(json.dumps(ohlc_sub))
        await ws.send(json.dumps(ticker_sub))
        logger.info(
            "Subscribed to OHLC (interval=%d) and ticker for %s.",
            self._interval,
            self._pairs,
        )

    async def _receive_loop(self, ws: Any) -> None:
        """Process incoming WebSocket messages until disconnected."""
        async for raw_msg in ws:
            if self._stop_event.is_set():
                return
            try:
                msg = json.loads(raw_msg)
                await self._handle_message(msg)
            except Exception as exc:
                logger.warning("Error processing WS message: %s", exc)

    async def _handle_message(self, msg: dict) -> None:
        """Route an incoming message to the appropriate callback."""
        channel = msg.get("channel")
        data = msg.get("data")

        if not channel or not data:
            # Log subscription confirmations and errors for diagnostics
            method = msg.get("method")
            if method:
                logger.info("WS control message: method=%s success=%s", method, msg.get("success"))
                if not msg.get("success"):
                    logger.error("WS subscription error: %s", msg.get("error", msg))
            return

        if channel == "ohlc":
            for item in data if isinstance(data, list) else [data]:
                symbol = item.get("symbol", "")
                candle = {
                    "timestamp": item.get("timestamp"),
                    "open": float(item.get("open", 0)),
                    "high": float(item.get("high", 0)),
                    "low": float(item.get("low", 0)),
                    "close": float(item.get("close", 0)),
                    "volume": float(item.get("volume", 0)),
                }
                logger.debug(
                    "OHLC received: symbol=%s close=%.2f (subscribed pairs: %s)",
                    symbol, candle["close"], self._pairs,
                )
                if symbol not in self._pairs:
                    logger.warning(
                        "Symbol mismatch: WS returned '%s' but subscribed pairs are %s",
                        symbol, self._pairs,
                    )
                try:
                    await self._on_candle(symbol, candle)
                except Exception as exc:
                    logger.warning("Candle callback error for %s: %s", symbol, exc)

        elif channel == "ticker":
            for item in data if isinstance(data, list) else [data]:
                symbol = item.get("symbol", "")
                try:
                    await self._on_ticker(symbol, item)
                except Exception as exc:
                    logger.warning("Ticker callback error for %s: %s", symbol, exc)

    # ------------------------------------------------------------------
    # REST fallback
    # ------------------------------------------------------------------

    async def _rest_polling_loop(self) -> None:
        """Poll Kraken REST API as a fallback when the WebSocket is unavailable."""
        logger.info("Starting REST polling fallback (interval=%d min).", self._interval)
        while not self._stop_event.is_set():
            for pair in self._pairs:
                try:
                    df = await self._rest_client.get_ohlc(pair, interval=self._interval)
                    if not df.empty:
                        latest = df.iloc[-1]
                        candle = {
                            "timestamp": latest.get("timestamp"),
                            "open": float(latest["open"]),
                            "high": float(latest["high"]),
                            "low": float(latest["low"]),
                            "close": float(latest["close"]),
                            "volume": float(latest["volume"]),
                        }
                        await self._on_candle(pair, candle)
                except Exception as exc:
                    logger.warning("REST polling error for %s: %s", pair, exc)

            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self._interval * 60,
                )
                return  # stop event was set
            except asyncio.TimeoutError:
                pass
