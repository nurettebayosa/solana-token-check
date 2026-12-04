"""Turn raw token data into plain-language risk findings.

Each finding has a level (red / yellow / green) and a message key that i18n.py
renders in English or Indonesian. No jargon reaches the user.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .onchain import transfer_fee_bps

RED, YELLOW, GREEN = "red", "yellow", "green"

# Issuer-backed stablecoins keep mint/freeze powers on purpose (compliance).
KNOWN_STABLES = {
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB",  # USDT
    "2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo",  # PYUSD
}


@dataclass
class Finding:
    level: str
    key: str
    params: dict = field(default_factory=dict)


@dataclass
class Report:
    name: str
    symbol: str
    address: str
    price_usd: float | None
    liquidity_usd: float
    findings: list[Finding]
    verdict: str  # red / yellow / green
    pool_count: int
    top_pool: str | None


def _f(x, default=0.0) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def _age_hours(iso: str | None) -> float | None:
    if not iso:
        return None
    t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - t).total_seconds() / 3600


def analyze(address: str, data: dict) -> Report:
    info, pools = data["info"], data["pools"]
    out: list[Finding] = []

    # 1. Can the team print or freeze tokens? Prefer the onchain mint account.
    chain = data.get("chain") or {}
    if chain.get("is_mint"):
        mint_on = chain.get("mint_authority") is not None
        freeze_on = chain.get("freeze_authority") is not None
    else:
        mint_on = {"yes": True, "no": False}.get(info.get("mint_authority"))
        freeze_on = {"yes": True, "no": False}.get(info.get("freeze_authority"))
    pools_liq = sum(_f(p.get("reserve_in_usd")) for p in pools)
    main_price = max(pools, key=lambda p: _f(p.get("reserve_in_usd")), default={}).get("token_price_usd")
    stable = address in KNOWN_STABLES or (
        bool(info.get("coingecko_coin_id")) and 0.98 <= _f(main_price) <= 1.02 and pools_liq >= 1_000_000)
    if stable and (mint_on or freeze_on):
        out.append(Finding(YELLOW, "stable_issuer"))
        mint_on = freeze_on = None  # explained by the line above
    if mint_on is True:
        out.append(Finding(RED, "mint_on"))
    elif mint_on is False:
        out.append(Finding(GREEN, "mint_off"))
    if freeze_on is True:
        out.append(Finding(RED, "freeze_on"))
    elif freeze_on is False:
        out.append(Finding(GREEN, "freeze_off"))
    if info.get("is_honeypot") == "yes":
        out.append(Finding(RED, "honeypot"))

    # 1b. Token-2022 extensions most checkers miss.
    ext = chain.get("extensions") or {}
    listed = bool(info.get("coingecko_coin_id"))
    if "permanentDelegate" in ext and (ext["permanentDelegate"] or {}).get("delegate"):
        out.append(Finding(YELLOW if listed else RED, "perm_delegate"))
    bps = transfer_fee_bps(ext)
    if bps > 0:
        out.append(Finding(RED if bps >= 500 else YELLOW, "transfer_fee", {"pct": bps / 100}))
    elif (ext.get("transferFeeConfig") or {}).get("transferFeeConfigAuthority"):
        out.append(Finding(YELLOW, "fee_switch"))
    if (ext.get("transferHook") or {}).get("programId"):
        out.append(Finding(YELLOW, "transfer_hook"))
    if "nonTransferable" in ext:
        out.append(Finding(RED, "non_transferable"))
    if (ext.get("defaultAccountState") or {}).get("accountState") == "frozen":
        out.append(Finding(RED, "default_frozen"))

    # 2. Liquidity: can you actually sell?
    liq = sum(_f(p.get("reserve_in_usd")) for p in pools)
    if liq < 10_000:
        out.append(Finding(RED, "liq_tiny", {"usd": liq}))
    elif liq < 100_000:
        out.append(Finding(YELLOW, "liq_low", {"usd": liq}))
    else:
        out.append(Finding(GREEN, "liq_ok", {"usd": liq}))

    # 3. Age of the oldest pool
    ages = [a for a in (_age_hours(p.get("pool_created_at")) for p in pools) if a is not None]
    if ages:
        age = max(ages)
        if age < 24:
            out.append(Finding(RED, "age_new", {"hours": age}))
        elif age < 24 * 7:
            out.append(Finding(YELLOW, "age_week", {"days": age / 24}))
        else:
            out.append(Finding(GREEN, "age_ok", {"days": age / 24}))

    # 4. Who holds it?
    holders = info.get("holders") or {}
    dist = holders.get("distribution_percentage") or {}
    top10 = _f(dist.get("top_10"), None) if dist.get("top_10") is not None else None
    if top10 is not None:
        if top10 >= 80:
            out.append(Finding(YELLOW if stable else RED, "top10_high", {"pct": top10}))
        elif top10 >= 50:
            out.append(Finding(YELLOW, "top10_mid", {"pct": top10}))
        else:
            out.append(Finding(GREEN, "top10_ok", {"pct": top10}))
    dev = info.get("developer_holding_percentage")
    if dev is not None and _f(dev) >= 10:
        out.append(Finding(RED if _f(dev) >= 30 else YELLOW, "dev_holds", {"pct": _f(dev)}))
    count = holders.get("count")
    if count is not None and _f(count) < 100:
        out.append(Finding(YELLOW, "few_holders", {"n": int(_f(count))}))

    # 5. Selling pressure in the last hours (main pool)
    main = max(pools, key=lambda p: _f(p.get("reserve_in_usd")), default=None)
    if main:
        tx = (main.get("transactions") or {}).get("h1") or {}
        buys, sells = int(_f(tx.get("buys"))), int(_f(tx.get("sells")))
        if buys + sells >= 20 and sells > buys * 2:
            out.append(Finding(YELLOW, "sell_pressure", {"buys": buys, "sells": sells}))
        chg = _f((main.get("price_change_percentage") or {}).get("h24"), None)
        if chg is not None and chg <= -50:
            out.append(Finding(RED, "dump_24h", {"pct": chg}))

    # 6. Recognition signals
    if info.get("coingecko_coin_id"):
        out.append(Finding(GREEN, "cg_listed"))
    if not pools:
        out.append(Finding(RED, "no_pool"))

    reds = sum(f.level == RED for f in out)
    yellows = sum(f.level == YELLOW for f in out)
    mature = any(f.key == "age_ok" for f in out) and any(f.key == "liq_ok" for f in out)
    if reds:
        verdict = RED
    elif yellows >= 2 or (yellows == 1 and not mature):
        verdict = YELLOW
    else:
        verdict = GREEN
    order = {RED: 0, YELLOW: 1, GREEN: 2}
    out.sort(key=lambda f: order[f.level])
    return Report(
        name=info.get("name") or "?",
        symbol=info.get("symbol") or "?",
        address=address,
        price_usd=_f(main.get("token_price_usd") or main.get("base_token_price_usd"), None) if main else None,
        liquidity_usd=liq,
        findings=out,
        verdict=verdict,
        pool_count=len(pools),
        top_pool=main.get("address") if main else None,
    )
