"""Solana Actions / Blinks: a shareable token check with a guarded buy button.

GET  /api/actions/check/{mint}           -> card with the verdict; buy buttons are
                                            disabled when the token is high risk.
POST /api/actions/check/{mint}?amount=x  -> Jupiter swap transaction (SOL -> token)
                                            for the wallet in the request body.
"""
from __future__ import annotations

import httpx

from .analyze import RED, analyze
from .data import fetch_token
from .i18n import ICON, t

SOL = "So11111111111111111111111111111111111111112"
JUP = "https://lite-api.jup.ag/swap/v1"
SOLANA_MAINNET = "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp"

ACTION_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,POST,PUT,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization, Content-Encoding, Accept-Encoding, "
                                    "X-Action-Version, X-Blockchain-Ids",
    "Access-Control-Expose-Headers": "X-Action-Version, X-Blockchain-Ids",
    "X-Action-Version": "2.4",
    "X-Blockchain-Ids": SOLANA_MAINNET,
}


def actions_json() -> dict:
    return {"rules": [{"pathPattern": "/blink/*", "apiPath": "/api/actions/check/*"},
                      {"pathPattern": "/check/*", "apiPath": "/api/actions/check/*"}]}


async def action_card(mint: str, base: str, lang: str = "en") -> dict:
    data = await fetch_token(mint)
    r = analyze(mint, data)
    lines = [t(lang, f"verdict_{r.verdict}").replace("*", "")]
    for f in r.findings[:5]:
        params = {k: v for k, v in f.params.items()}
        if "usd" in params:
            from .i18n import usd
            params["usd"] = usd(params["usd"])
        if "hours" in params:
            h = params.pop("hours")
            params["when"] = f"{max(1, round(h * 60))} minutes" if h < 1 else f"{h:.0f} hours"
        lines.append(f"{ICON[f.level]} " + t(lang, f.key, **params).replace("*", ""))
    blocked = r.verdict == RED
    href = f"{base}/api/actions/check/{mint}?amount="
    if blocked:
        acts = [{"type": "transaction", "label": "Buy blocked: high risk", "href": href + "0.05"}]
    else:
        acts = [
            {"type": "transaction", "label": "Buy 0.05 SOL", "href": href + "0.05"},
            {"type": "transaction", "label": "Buy 0.1 SOL", "href": href + "0.1"},
            {"type": "transaction", "label": "Buy", "href": href + "{amount}",
             "parameters": [{"name": "amount", "label": "SOL amount", "type": "number", "required": True,
                             "min": 0.001, "max": 50}]},
        ]
    return {
        "type": "action",
        "icon": data["info"].get("image_url") or f"{base}/icon.png",
        "title": f"{ICON[r.verdict]} {r.name} ({r.symbol}): safety check",
        "description": "\n".join(lines) + "\nData: CoinGecko API + Solana onchain. Not financial advice.",
        "label": "Buy blocked" if blocked else "Buy",
        "disabled": blocked,
        "links": {"actions": acts},
        "error": {"message": "High risk token: buying is disabled by Token Check."} if blocked else None,
    }


async def buy_transaction(mint: str, account: str, amount_sol: float) -> dict:
    """Refuse high-risk tokens even if someone calls POST directly."""
    r = analyze(mint, await fetch_token(mint))
    if r.verdict == RED:
        raise ValueError("High risk token: Token Check will not build a buy transaction.")
    if not 0 < amount_sol <= 50:
        raise ValueError("Amount must be between 0 and 50 SOL.")
    lamports = int(amount_sol * 1_000_000_000)
    async with httpx.AsyncClient() as c:
        q = await c.get(f"{JUP}/quote", params={"inputMint": SOL, "outputMint": mint, "amount": lamports,
                                                "slippageBps": 100}, timeout=20)
        q.raise_for_status()
        s = await c.post(f"{JUP}/swap", json={"quoteResponse": q.json(), "userPublicKey": account,
                                              "dynamicComputeUnitLimit": True,
                                              "prioritizationFeeLamports": "auto"}, timeout=30)
        s.raise_for_status()
    return {"type": "transaction", "transaction": s.json()["swapTransaction"],
            "message": f"Buying {r.symbol} with {amount_sol:g} SOL via Jupiter. Checked by Token Check."}
