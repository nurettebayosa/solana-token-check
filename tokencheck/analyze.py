"""Turn raw token data into plain-language risk findings.

Each finding has a level (red / yellow / green) and a message key that i18n.py
renders in English or Indonesian. No jargon reaches the user.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

RED, YELLOW, GREEN = "red", "yellow", "green"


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

    # 1. Can the team print or freeze tokens?
    if info.get("mint_authority") == "yes":
        out.append(Finding(RED, "mint_on"))
    elif info.get("mint_authority") == "no":
        out.append(Finding(GREEN, "mint_off"))
    if info.get("freeze_authority") == "yes":
        out.append(Finding(RED, "freeze_on"))
    elif info.get("freeze_authority") == "no":
        out.append(Finding(GREEN, "freeze_off"))
    if info.get("is_honeypot") == "yes":
        out.append(Finding(RED, "honeypot"))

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
            out.append(Finding(RED, "top10_high", {"pct": top10}))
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
