"""
Crypto price oracle using DexScreener (primary) and CoinGecko (fallback).

DexScreener API is free and requires no key.
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings

logger = logging.getLogger(__name__)

DEXSCREENER_BASE = "https://api.dexscreener.com"
COINGECKO_BASE = "https://api.coingecko.com/api/v3"


@dataclass
class TokenInfo:
    address: str
    symbol: str
    name: str
    chain: str
    pair_address: str | None

    price_usd: float | None
    mcap_usd: float | None
    fdv_usd: float | None
    volume_24h: float | None

    # CoinGecko ATH (may not be available for new/DEX-only tokens)
    ath_usd: float | None = None


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
async def _get(client: httpx.AsyncClient, url: str, **kwargs) -> dict | list | None:
    try:
        resp = await client.get(url, timeout=10.0, **kwargs)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        logger.warning("HTTP error fetching %s: %s", url, exc)
        raise


async def lookup_token_by_address(address: str) -> Optional[TokenInfo]:
    """Look up a token by its contract address via DexScreener."""
    url = f"{DEXSCREENER_BASE}/latest/dex/tokens/{address}"
    async with httpx.AsyncClient() as client:
        try:
            data = await _get(client, url)
        except Exception:
            return None

    if not data or not data.get("pairs"):
        return None

    # Pick the pair with the highest liquidity
    pairs = data["pairs"]
    pairs.sort(key=lambda p: p.get("liquidity", {}).get("usd", 0) or 0, reverse=True)
    pair = pairs[0]

    base = pair.get("baseToken", {})
    if base.get("address", "").lower() != address.lower():
        # Token might be the quote token; try to find correct side
        quote = pair.get("quoteToken", {})
        if quote.get("address", "").lower() == address.lower():
            base = quote

    price_usd = _safe_float(pair.get("priceUsd"))
    mcap = _safe_float(pair.get("marketCap") or pair.get("fdv"))
    fdv = _safe_float(pair.get("fdv"))
    vol = _safe_float(pair.get("volume", {}).get("h24"))

    return TokenInfo(
        address=address,
        symbol=base.get("symbol", ""),
        name=base.get("name", ""),
        chain=pair.get("chainId", ""),
        pair_address=pair.get("pairAddress"),
        price_usd=price_usd,
        mcap_usd=mcap,
        fdv_usd=fdv,
        volume_24h=vol,
    )


async def lookup_token_by_ticker(ticker: str) -> Optional[TokenInfo]:
    """Look up a token by ticker symbol via DexScreener search."""
    url = f"{DEXSCREENER_BASE}/latest/dex/search/?q={ticker}"
    async with httpx.AsyncClient() as client:
        try:
            data = await _get(client, url)
        except Exception:
            return None

    if not data or not data.get("pairs"):
        return None

    # Filter to only pairs where the base token matches the ticker exactly
    matched = [
        p for p in data["pairs"]
        if p.get("baseToken", {}).get("symbol", "").upper() == ticker.upper()
    ]
    if not matched:
        matched = data["pairs"]

    matched.sort(key=lambda p: p.get("liquidity", {}).get("usd", 0) or 0, reverse=True)
    pair = matched[0]
    base = pair.get("baseToken", {})

    return TokenInfo(
        address=base.get("address", ticker),
        symbol=base.get("symbol", ticker),
        name=base.get("name", ticker),
        chain=pair.get("chainId", ""),
        pair_address=pair.get("pairAddress"),
        price_usd=_safe_float(pair.get("priceUsd")),
        mcap_usd=_safe_float(pair.get("marketCap") or pair.get("fdv")),
        fdv_usd=_safe_float(pair.get("fdv")),
        volume_24h=_safe_float(pair.get("volume", {}).get("h24")),
    )


async def get_token_ath(coingecko_id: str) -> float | None:
    """Fetch all-time-high price from CoinGecko."""
    headers = {}
    if settings.COINGECKO_API_KEY:
        headers["x-cg-pro-api-key"] = settings.COINGECKO_API_KEY

    url = f"{COINGECKO_BASE}/coins/{coingecko_id}"
    params = {"localization": "false", "tickers": "false", "community_data": "false"}
    async with httpx.AsyncClient(headers=headers) as client:
        try:
            data = await _get(client, url, params=params)
        except Exception:
            return None

    if not data:
        return None
    return _safe_float(data.get("market_data", {}).get("ath", {}).get("usd"))


async def get_current_prices_batch(addresses: list[str]) -> dict[str, TokenInfo]:
    """Fetch current prices for multiple token addresses concurrently."""
    tasks = [lookup_token_by_address(addr) for addr in addresses]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    output: dict[str, TokenInfo] = {}
    for addr, result in zip(addresses, results):
        if isinstance(result, TokenInfo):
            output[addr] = result
    return output


def _safe_float(val) -> float | None:
    try:
        return float(val) if val is not None else None
    except (TypeError, ValueError):
        return None
