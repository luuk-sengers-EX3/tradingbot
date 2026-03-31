"""Kraken Futures REST API client for perpetual and fixed-term futures contracts."""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import time

import httpx

logger = logging.getLogger(__name__)

FUTURES_BASE_URL = "https://futures.kraken.com"
API_V3 = "/derivatives/api/v3"


class KrakenFuturesApiError(Exception):
    """Raised when the Kraken Futures API returns an error or request fails."""
    pass


class KrakenFuturesClient:
    """Async REST client for the Kraken Futures exchange API (perpetuals & fixed)."""

    def __init__(self, api_key: str = "", api_secret: str = "") -> None:
        self._api_key = api_key
        self._api_secret = api_secret
        self._client = httpx.AsyncClient(base_url=FUTURES_BASE_URL, timeout=30.0)

    def _sign(self, endpoint: str, post_data: str, nonce: str) -> str:
        """Generate Kraken Futures HMAC-SHA512 authentication header value."""
        # Kraken Futures signing: SHA256(postData + nonce + endpoint) then HMAC-SHA512
        message = post_data + nonce + endpoint
        sha256_hash = hashlib.sha256(message.encode()).digest()
        secret_decoded = base64.b64decode(self._api_secret)
        signature = hmac.new(secret_decoded, sha256_hash, hashlib.sha512)
        return base64.b64encode(signature.digest()).decode()

    def _auth_headers(self, endpoint: str, post_data: str = "") -> dict[str, str]:
        """Build authentication headers for a private request."""
        if not self._api_key or not self._api_secret:
            raise KrakenFuturesApiError("Futures API key and secret are required.")
        nonce = str(int(time.time() * 1000))
        return {
            "APIKey": self._api_key,
            "Nonce": nonce,
            "Authent": self._sign(endpoint, post_data, nonce),
        }

    async def _public_get(self, path: str, params: dict | None = None) -> dict:
        url = f"{API_V3}/{path}"
        try:
            resp = await self._client.get(url, params=params or {})
            resp.raise_for_status()
            body = resp.json()
            if body.get("result") == "error":
                raise KrakenFuturesApiError(f"Futures API error: {body.get('error')}")
            return body
        except KrakenFuturesApiError:
            raise
        except Exception as exc:
            raise KrakenFuturesApiError(f"Futures public GET {path} failed: {exc}") from exc

    async def _private_get(self, path: str, params: dict | None = None) -> dict:
        endpoint = path  # just the path portion for signing
        url = f"{API_V3}/{path}"
        headers = self._auth_headers(endpoint)
        try:
            resp = await self._client.get(url, params=params or {}, headers=headers)
            resp.raise_for_status()
            body = resp.json()
            if body.get("result") == "error":
                raise KrakenFuturesApiError(f"Futures API error: {body.get('error')}")
            return body
        except KrakenFuturesApiError:
            raise
        except Exception as exc:
            raise KrakenFuturesApiError(f"Futures private GET {path} failed: {exc}") from exc

    async def _private_post(self, path: str, data: dict | None = None) -> dict:
        from urllib.parse import urlencode
        endpoint = path
        post_data = urlencode(data or {})
        url = f"{API_V3}/{path}"
        headers = self._auth_headers(endpoint, post_data)
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        try:
            resp = await self._client.post(url, content=post_data, headers=headers)
            resp.raise_for_status()
            body = resp.json()
            if body.get("result") == "error":
                raise KrakenFuturesApiError(f"Futures API error: {body.get('error')}")
            return body
        except KrakenFuturesApiError:
            raise
        except Exception as exc:
            raise KrakenFuturesApiError(f"Futures private POST {path} failed: {exc}") from exc

    # --- Public endpoints ---

    async def get_instruments(self) -> list[dict]:
        """List all available futures instruments."""
        body = await self._public_get("instruments")
        return body.get("instruments", [])

    async def get_ticker(self, symbol: str) -> dict:
        """Get ticker for a futures symbol, e.g. PF_XBTUSD."""
        body = await self._public_get("tickers")
        tickers = body.get("tickers", [])
        for t in tickers:
            if t.get("symbol") == symbol:
                return t
        return {}

    async def get_orderbook(self, symbol: str) -> dict:
        """Get order book for a futures symbol."""
        return await self._public_get("orderbook", {"symbol": symbol})

    async def get_history(self, symbol: str, lastTime: str | None = None) -> dict:
        """Get trade history for a futures symbol."""
        params: dict = {"symbol": symbol}
        if lastTime:
            params["lastTime"] = lastTime
        return await self._public_get("history", params)

    # --- Private endpoints ---

    async def get_accounts(self) -> dict:
        """Get futures account balances and margin info."""
        return await self._private_get("accounts")

    async def get_open_positions(self) -> list[dict]:
        """Get currently open futures positions."""
        body = await self._private_get("openpositions")
        return body.get("openPositions", [])

    async def get_open_orders(self) -> list[dict]:
        """Get currently open futures orders."""
        body = await self._private_get("openorders")
        return body.get("openOrders", [])

    async def place_order(
        self,
        symbol: str,
        side: str,  # "buy" or "sell"
        order_type: str,  # "mkt" or "lmt"
        size: float,
        limit_price: float | None = None,
    ) -> dict:
        """Place a futures order.

        Args:
            symbol: e.g. "PF_XBTUSD"
            side: "buy" or "sell"
            order_type: "mkt" for market, "lmt" for limit
            size: contract size
            limit_price: required for limit orders
        """
        data: dict = {
            "orderType": order_type,
            "symbol": symbol,
            "side": side,
            "size": str(size),
        }
        if limit_price is not None:
            data["limitPrice"] = str(limit_price)
        return await self._private_post("sendorder", data)

    async def cancel_order(self, order_id: str) -> dict:
        """Cancel an open futures order by ID."""
        return await self._private_post("cancelorder", {"order_id": order_id})

    async def test_connection(self) -> bool:
        """Test connectivity to the Kraken Futures API."""
        try:
            await self._public_get("instruments")
            return True
        except Exception as exc:
            logger.warning("Kraken Futures connection test failed: %s", exc)
            return False

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()
