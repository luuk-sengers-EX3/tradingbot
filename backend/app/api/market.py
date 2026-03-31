"""Market data API routes — public Kraken data (no authentication required)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Query, Request

from app.exchange.kraken_client import KrakenClient
from app.schemas.common import ApiResponse, error_response, success_response

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/market", tags=["market"])


def _get_client(request: Request) -> KrakenClient:
    """Return the engine's Kraken client or create a keyless one for public data."""
    engine = request.app.state.trading_engine
    client = getattr(engine, "_kraken_client", None)
    if client is not None:
        return client
    return KrakenClient()


@router.get("/pairs", response_model=ApiResponse)
async def list_pairs() -> ApiResponse:
    """Return a list of common Kraken trading pairs."""
    # Hardcoded list of popular Kraken pairs — avoids an API call
    pairs = [
        "XBT/USD", "XBT/EUR", "XBT/GBP",
        "ETH/USD", "ETH/EUR", "ETH/XBT",
        "SOL/USD", "SOL/EUR",
        "DOT/USD", "DOT/EUR",
        "ADA/USD", "ADA/EUR",
        "AVAX/USD", "LINK/USD",
        "MATIC/USD", "ATOM/USD",
        "XRP/USD", "DOGE/USD",
        "LTC/USD", "UNI/USD",
        "AAVE/USD", "ALGO/USD",
        "FIL/USD", "XLM/USD",
        "EOS/USD", "TRX/USD",
        "NEAR/USD", "APE/USD",
        "SAND/USD", "MANA/USD",
        "BTC/USD", "ETH/BTC",
    ]
    return success_response(sorted(pairs))


@router.get("/ohlc", response_model=ApiResponse)
async def get_ohlc(
    pair: str = Query(...),
    interval: int = 5,
    request: Request = None,
) -> ApiResponse:
    """Fetch OHLCV candle data for the specified pair."""
    client = _get_client(request)
    own_client = (
        not hasattr(request.app.state.trading_engine, "_kraken_client")
        or getattr(request.app.state.trading_engine, "_kraken_client", None) is None
    )
    normalized = KrakenClient._normalize_rest_pair(pair)
    try:
        df = await client.get_ohlc(normalized, interval=interval)
        df = df.rename(columns={"timestamp": "time"})
        df["time"] = df["time"].astype(int)
        data = df.to_dict("records")
        return success_response(data)
    except Exception as exc:
        logger.error("Failed to fetch OHLC for %s: %s", pair, exc)
        return error_response(f"Failed to fetch OHLC data: {exc}")
    finally:
        if own_client:
            await client.close()


@router.get("/ticker", response_model=ApiResponse)
async def get_ticker(
    pair: str = Query(...),
    request: Request = None,
) -> ApiResponse:
    """Fetch the latest ticker data for the specified pair."""
    client = _get_client(request)
    own_client = (
        not hasattr(request.app.state.trading_engine, "_kraken_client")
        or getattr(request.app.state.trading_engine, "_kraken_client", None) is None
    )
    normalized = KrakenClient._normalize_rest_pair(pair)
    try:
        data = await client.get_ticker(normalized)
        return success_response(data)
    except Exception as exc:
        logger.error("Failed to fetch ticker for %s: %s", pair, exc)
        return error_response(f"Failed to fetch ticker data: {exc}")
    finally:
        if own_client:
            await client.close()


@router.get("/orderbook", response_model=ApiResponse)
async def get_orderbook(
    pair: str = Query(...),
    count: int = 25,
    request: Request = None,
) -> ApiResponse:
    """Fetch the order book for the specified pair."""
    client = _get_client(request)
    own_client = (
        not hasattr(request.app.state.trading_engine, "_kraken_client")
        or getattr(request.app.state.trading_engine, "_kraken_client", None) is None
    )
    normalized = KrakenClient._normalize_rest_pair(pair)
    try:
        raw = await client.get_order_book(normalized, count=count)
        # Kraken returns {pair_key: {bids: [[price, vol, ts], ...], asks: [...]}}
        # Normalize to {bids: [{price, volume}], asks: [{price, volume}]}
        bids: list[dict] = []
        asks: list[dict] = []
        for pair_data in raw.values():
            if isinstance(pair_data, dict):
                bids = [{"price": float(e[0]), "volume": float(e[1])} for e in pair_data.get("bids", [])]
                asks = [{"price": float(e[0]), "volume": float(e[1])} for e in pair_data.get("asks", [])]
                break
        return success_response({"bids": bids, "asks": asks})
    except Exception as exc:
        logger.error("Failed to fetch order book for %s: %s", pair, exc)
        return error_response(f"Failed to fetch order book: {exc}")
    finally:
        if own_client:
            await client.close()


@router.get("/pair-info", response_model=ApiResponse)
async def get_pair_info(
    pair: str = Query(...),
    request: Request = None,
) -> ApiResponse:
    """Return precision metadata for a trading pair.

    Returns pair_decimals (price precision) and lot_decimals (quantity precision)
    from Kraken's AssetPairs endpoint.
    """
    client = _get_client(request)
    own_client = (
        not hasattr(request.app.state.trading_engine, "_kraken_client")
        or getattr(request.app.state.trading_engine, "_kraken_client", None) is None
    )
    normalized = KrakenClient._normalize_rest_pair(pair)
    try:
        raw = await client.get_asset_pairs([normalized])
        # Kraken returns {pair_key: {pair_decimals: N, lot_decimals: N, ...}}
        for pair_key, info in raw.items():
            if isinstance(info, dict):
                return success_response({
                    "pair": pair,
                    "pair_decimals": info.get("pair_decimals", 2),
                    "lot_decimals": info.get("lot_decimals", 8),
                    "ordermin": info.get("ordermin", "0"),
                })
        return success_response({
            "pair": pair,
            "pair_decimals": 2,
            "lot_decimals": 8,
            "ordermin": "0",
        })
    except Exception as exc:
        logger.error("Failed to fetch pair info for %s: %s", pair, exc)
        return error_response(f"Failed to fetch pair info: {exc}")
    finally:
        if own_client:
            await client.close()


@router.get("/exchange-rate", response_model=ApiResponse)
async def get_exchange_rate(
    from_currency: str = Query("USD", alias="from"),
    to: str = Query("EUR"),
    request: Request = None,
) -> ApiResponse:
    """Fetch exchange rate between two currencies."""
    client = _get_client(request)
    own_client = (
        getattr(request.app.state.trading_engine, "_kraken_client", None) is None
    )
    try:
        # Kraken pair for USD/EUR is USDEUR or use EURUSD inverted
        pair = (
            f"{to}{from_currency}"
            if to == "EUR" and from_currency == "USD"
            else f"{from_currency}{to}"
        )
        data = await client.get_ticker(pair)
        # Extract best ask price from ticker result
        # Kraken ticker result format: {pair_key: {a: [ask, ...], b: [bid, ...], c: [last, ...]}}
        rate = 1.0
        for pair_key, ticker_data in data.items():
            if isinstance(ticker_data, dict):
                c = ticker_data.get("c", [None])
                if c and c[0]:
                    raw_rate = float(c[0])
                    # If pair is EURUSD, rate is EUR per USD, invert for USD to EUR
                    if pair == f"{to}{from_currency}":
                        rate = raw_rate
                    else:
                        rate = 1.0 / raw_rate if raw_rate > 0 else 1.0
                    break
        return success_response({"from": from_currency, "to": to, "rate": rate})
    except Exception as exc:
        logger.error("Failed to fetch exchange rate %s->%s: %s", from_currency, to, exc)
        # Return fallback rate
        return success_response({"from": from_currency, "to": to, "rate": 0.92})
    finally:
        if own_client:
            await client.close()
