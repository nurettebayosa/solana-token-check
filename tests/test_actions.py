import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from tokencheck import actions


def iso(h):
    return (datetime.now(timezone.utc) - timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")


def data(mint_auth):
    return {"info": {"name": "T", "symbol": "T", "mint_authority": mint_auth, "freeze_authority": "no",
                     "coingecko_coin_id": "t", "holders": {"distribution_percentage": {"top_10": "20"}}},
            "pools": [{"reserve_in_usd": "2000000", "pool_created_at": iso(24 * 400), "token_price_usd": "0.01",
                       "transactions": {"h1": {"buys": 5, "sells": 5}},
                       "price_change_percentage": {"h24": "0"}, "address": "p"}]}


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


def test_red_token_blink_is_disabled(monkeypatch):
    async def fake(_):
        return data("yes")
    monkeypatch.setattr(actions, "fetch_token", fake)
    card = run(actions.action_card("Mint111", "https://x"))
    assert card["disabled"] is True and len(card["links"]["actions"]) == 1
    with pytest.raises(ValueError):
        run(actions.buy_transaction("Mint111", "Wallet", 0.1))


def test_safe_token_blink_offers_buys(monkeypatch):
    async def fake(_):
        return data("no")
    monkeypatch.setattr(actions, "fetch_token", fake)
    card = run(actions.action_card("Mint111", "https://x"))
    assert card["disabled"] is False
    hrefs = [a["href"] for a in card["links"]["actions"]]
    assert "https://x/api/actions/check/Mint111?amount=0.05" in hrefs


def test_blink_page_locks_red_and_escapes(monkeypatch):
    from tokencheck.blink_page import render_blink_page
    async def fake(_):
        d = data("yes"); d["info"]["name"] = "<script>x</script>"; return d
    monkeypatch.setattr(actions, "fetch_token", fake)
    page = render_blink_page(run(actions.action_card("Mint111", "https://x")), "https://x/api/actions/check/Mint111")
    assert "<button disabled>" in page and "<script>x</script>" not in page
