"""Read the token mint straight from Solana, so the most important checks do not
depend on any indexer: who can mint, who can freeze, and Token-2022 extensions
that most checkers ignore (permanent delegate, transfer fees, transfer hooks).
"""
from __future__ import annotations

import os

import httpx

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"
TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS5EtFDkzV7Q8ty5EJmJdgPCo"


def rpc_url() -> str:
    return os.getenv("SOLANA_RPC_URL") or DEFAULT_RPC


async def fetch_mint(address: str) -> dict | None:
    """Return parsed mint info, or None when the RPC is unavailable."""
    body = {"jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
            "params": [address, {"encoding": "jsonParsed", "commitment": "confirmed"}]}
    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(rpc_url(), json=body, timeout=15)
            r.raise_for_status()
            value = r.json().get("result", {}).get("value")
    except (httpx.HTTPError, ValueError):
        return None
    if not value:
        return {"exists": False}
    parsed = (value.get("data") or {}).get("parsed") if isinstance(value.get("data"), dict) else None
    if not parsed or parsed.get("type") != "mint":
        return {"exists": True, "is_mint": False}
    info = parsed["info"]
    ext = {e["extension"]: e.get("state", {}) for e in info.get("extensions", [])}
    return {
        "exists": True,
        "is_mint": True,
        "program": "token-2022" if value.get("owner") == TOKEN_2022 else "spl-token",
        "mint_authority": info.get("mintAuthority"),
        "freeze_authority": info.get("freezeAuthority"),
        "supply": int(info.get("supply", 0)),
        "decimals": info.get("decimals"),
        "extensions": ext,
    }


def transfer_fee_bps(ext: dict) -> int:
    cfg = ext.get("transferFeeConfig") or {}
    fees = [cfg.get("newerTransferFee") or {}, cfg.get("olderTransferFee") or {}]
    return max((int(f.get("transferFeeBasisPoints") or 0) for f in fees), default=0)
