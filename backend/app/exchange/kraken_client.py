"""Kraken REST API client with HMAC-SHA512 authentication and rate limiting."""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import httpx
import pandas as pd

logger = logging.getLogger(__name__)

BASE_URL = "https://api.kraken.com"


class KrakenApiError(Exception):
    """Raised when the Kraken API returns an error or a request fails."""

    pass


class _TokenBucket:
    """Simple token-bucket rate limiter for Kraken API calls."""

    def __init__(self, max_tokens: int = 15, refill_interval: float = 3.0) -> None:
        self._max_tokens = max_tokens
        self._tokens = float(max_tokens)
        self._refill_interval = refill_interval
        self._last_refill = time.monotonic()

    async def acquire(self) -> None:
        """Wait until a token is available, then consume one."""
        import asyncio

        while True:
            now = time.monotonic()
            elapsed = now - self._last_refill
            self._tokens = min(
                self._max_tokens, self._tokens + elapsed / self._refill_interval
            )
            self._last_refill = now
            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return
            wait_time = (1.0 - self._tokens) * self._refill_interval
            await asyncio.sleep(wait_time)


class KrakenClient:
    """Asynchronous REST client for the Kraken exchange API.

    Can be instantiated without API keys for public-endpoint-only usage.
    """

    def __init__(
        self,
        api_key: str = "",
        api_secret: str = "",
    ) -> None:
        self._api_key = api_key
        self._api_secret = api_secret
        self._client = httpx.AsyncClient(base_url=BASE_URL, timeout=30.0)
        self._rate_limiter = _TokenBucket()

    # ------------------------------------------------------------------
    # Request signing
    # ------------------------------------------------------------------

    def _sign(self, url_path: str, data: dict[str, str]) -> dict[str, str]:
        """Generate Kraken HMAC-SHA512 signature headers."""
        if not self._api_key or not self._api_secret:
            raise KrakenApiError(
                "API key and secret are required for private endpoints."
            )

        nonce = data["nonce"]
        post_data = urlencode(data)
        encoded = (nonce + post_data).encode()
        message = url_path.encode() + hashlib.sha256(encoded).digest()
        signature = hmac.new(
            base64.b64decode(self._api_secret),
            message,
            hashlib.sha512,
        )
        return {
            "API-Key": self._api_key,
            "API-Sign": base64.b64encode(signature.digest()).decode(),
        }

    # ------------------------------------------------------------------
    # Low-level request helpers
    # ------------------------------------------------------------------

    async def _public_request(self, endpoint: str, params: dict | None = None) -> dict:
        """Send a GET request to a public Kraken endpoint."""
        await self._rate_limiter.acquire()
        url = f"/0/public/{endpoint}"
        try:
            resp = await self._client.get(url, params=params or {})
            resp.raise_for_status()
            body = resp.json()
            if body.get("error"):
                raise KrakenApiError(f"Kraken API error: {body['error']}")
            return body.get("result", {})
        except KrakenApiError:
            raise
        except Exception as exc:
            logger.error("Public request to %s failed: %s", endpoint, exc)
            raise KrakenApiError(f"Request to {endpoint} failed: {exc}") from exc

    async def _private_request(self, endpoint: str, data: dict | None = None) -> dict:
        """Send a POST request to a private Kraken endpoint with HMAC signing."""
        await self._rate_limiter.acquire()
        url_path = f"/0/private/{endpoint}"
        post_data = data or {}
        post_data["nonce"] = str(int(time.time() * 1000))
        headers = self._sign(url_path, post_data)
        try:
            resp = await self._client.post(url_path, data=post_data, headers=headers)
            resp.raise_for_status()
            body = resp.json()
            if body.get("error"):
                raise KrakenApiError(f"Kraken API error: {body['error']}")
            return body.get("result", {})
        except KrakenApiError:
            raise
        except Exception as exc:
            logger.error("Private request to %s failed: %s", endpoint, exc)
            raise KrakenApiError(f"Request to {endpoint} failed: {exc}") from exc

    # ------------------------------------------------------------------
    # Public endpoints
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_rest_pair(pair: str) -> str:
        """Strip slashes from a pair name for Kraken REST API compatibility.

        e.g. ``XBT/USD`` → ``XBTUSD``.
        """
        return pair.replace("/", "")

    async def get_ticker(self, pair: str) -> dict:
        """Fetch the latest ticker information for a trading pair."""
        result = await self._public_request(
            "Ticker", {"pair": self._normalize_rest_pair(pair)}
        )
        return result

    async def get_ohlc(self, pair: str, interval: int = 5) -> pd.DataFrame:
        """Fetch OHLCV candle data and return as a DataFrame.

        Returns a DataFrame with columns: timestamp, open, high, low, close, volume.
        """
        result = await self._public_request(
            "OHLC", {"pair": self._normalize_rest_pair(pair), "interval": str(interval)}
        )
        # Kraken returns {pair_key: [...], "last": ...}
        pair_key = [k for k in result if k != "last"]
        if not pair_key:
            return pd.DataFrame(
                columns=["timestamp", "open", "high", "low", "close", "volume"]
            )
        rows = result[pair_key[0]]
        df = pd.DataFrame(
            rows,
            columns=[
                "timestamp",
                "open",
                "high",
                "low",
                "close",
                "vwap",
                "volume",
                "count",
            ],
        )
        df = df[["timestamp", "open", "high", "low", "close", "volume"]]
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce")
        return df

    async def get_order_book(self, pair: str, count: int = 25) -> dict:
        """Fetch the order book for a trading pair."""
        result = await self._public_request(
            "Depth", {"pair": self._normalize_rest_pair(pair), "count": str(count)}
        )
        return result

    async def get_asset_pairs(self, pairs: list[str] | None = None) -> dict:
        """Fetch asset pair info including precision metadata.

        Returns dict mapping pair names to their info including
        pair_decimals (price precision) and lot_decimals (quantity precision).
        """
        params = {}
        if pairs:
            params["pair"] = ",".join(pairs)
        return await self._public_request("AssetPairs", params)

    # ------------------------------------------------------------------
    # Private endpoints
    # ------------------------------------------------------------------

    async def get_balance(self) -> dict:
        """Fetch account balances (requires API key)."""
        return await self._private_request("Balance")

    async def get_open_positions(self) -> dict:
        """Fetch currently open margin positions."""
        return await self._private_request("OpenPositions")

    async def add_order(
        self,
        pair: str,
        direction: str,
        order_type: str,
        volume: str,
        price: str | None = None,
        leverage: str | None = None,
    ) -> dict:
        """Place a new order on Kraken.

        Args:
            pair: Trading pair, e.g. "XXBTZUSD".
            direction: "buy" or "sell".
            order_type: "market" or "limit".
            volume: Order volume as a string.
            price: Limit price (required for limit orders).
            leverage: Leverage level, e.g. "2".

        Returns:
            Order result dict from Kraken.
        """
        data: dict[str, str] = {
            "pair": pair,
            "type": direction,
            "ordertype": order_type,
            "volume": volume,
        }
        if price is not None:
            data["price"] = price
        if leverage is not None:
            data["leverage"] = leverage
        return await self._private_request("AddOrder", data)

    async def cancel_order(self, txid: str) -> dict:
        """Cancel an open order by transaction ID."""
        return await self._private_request("CancelOrder", {"txid": txid})

    async def get_ws_token(self) -> str:
        """Obtain a WebSocket authentication token."""
        result = await self._private_request("GetWebSocketsToken")
        token = result.get("token", "")
        if not token:
            raise KrakenApiError("Failed to obtain WebSocket token.")
        return token

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    async def test_connection(self) -> bool:
        """Test connectivity to the Kraken API by fetching server time."""
        try:
            await self._public_request("Time")
            return True
        except Exception as exc:
            logger.warning("Kraken connection test failed: %s", exc)
            return False

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()
