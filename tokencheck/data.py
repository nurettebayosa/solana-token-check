"""Fetch token data from the CoinGecko onchain API (GeckoTerminal).

Uses the CoinGecko Pro/Demo onchain endpoints when a key is set, otherwise the
public GeckoTerminal API (same data, lower rate limit).
"""
from __future__ import annotations

import asyncio
import os
import time

import httpx

from .onchain import fetch_mint

NETWORK = "solana"
PUBLIC_BASE = "https://api.geckoterminal.com/api/v2"
PRO_BASE = "https://pro-api.coingecko.com/api/v3/onchain"
DEMO_BASE = "https://api.coingecko.com/api/v3/onchain"

_cache: dict[str, tuple[float, object]] = {}
CACHE_SECONDS = 60


def _clean_key(v: str | None) -> str:
    """Env values pasted through some shells carry a byte-order mark or a line break."""
    return (v or "").replace(chr(0xFEFF), "").strip()


def _base_and_headers() -> tuple[str, dict]:
    pro = _clean_key(os.getenv("COINGECKO_PRO_API_KEY"))
    demo = _clean_key(os.getenv("COINGECKO_DEMO_API_KEY"))
    h = {"accept": "application/json", "user-agent": "solana-token-check/1.0"}
    if pro:
        return PRO_BASE, {**h, "x-cg-pro-api-key": pro}
    if demo:
        return DEMO_BASE, {**h, "x-cg-demo-api-key": demo}
    return PUBLIC_BASE, h


class TokenNotFound(Exception):
    pass


async def _get(client: httpx.AsyncClient, path: str, params: dict | None = None):
    base, headers = _base_and_headers()
    key = base + path + str(sorted((params or {}).items()))
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]
    for attempt in range(4):
        r = await client.get(base + path, params=params, headers=headers, timeout=20)
        if r.status_code == 429 and attempt < 3:
            await asyncio.sleep(2 + attempt * 2)  # 2s, 4s, 6s: stay well inside a webhook timeout
            continue
        if r.status_code == 404:
            raise TokenNotFound(path)
        r.raise_for_status()
        data = r.json()
        _cache[key] = (time.time(), data)
        return data
    r.raise_for_status()


async def fetch_token(address: str) -> dict:
    """Return {'info': attrs, 'pools': [attrs...]} for a Solana token mint."""
    async with httpx.AsyncClient() as client:
        info, pools, chain = await asyncio.gather(
            _get(client, f"/networks/{NETWORK}/tokens/{address}/info"),
            _get(client, f"/networks/{NETWORK}/tokens/{address}/pools", {"page": 1}),
            fetch_mint(address),
        )
    pool_list = [p["attributes"] | {"dex": p.get("relationships", {}).get("dex", {}).get("data", {}).get("id")}
                 for p in pools.get("data", [])]
    return {"info": info["data"]["attributes"], "pools": pool_list, "chain": chain}
