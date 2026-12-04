from datetime import datetime, timedelta, timezone

from tokencheck.analyze import GREEN, RED, YELLOW, analyze
from tokencheck.i18n import render


def iso(hours_ago):
    return (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def pool(reserve, hours_ago, buys=10, sells=10, h24=0):
    return {
        "reserve_in_usd": str(reserve),
        "pool_created_at": iso(hours_ago),
        "token_price_usd": "0.01",
        "transactions": {"h1": {"buys": buys, "sells": sells}},
        "price_change_percentage": {"h24": str(h24)},
        "address": "pool1",
    }


def keys(r):
    return {f.key for f in r.findings}


def test_safe_mature_token_is_green():
    data = {"info": {"name": "Good", "symbol": "G", "mint_authority": "no", "freeze_authority": "no",
                     "holders": {"count": 50000, "distribution_percentage": {"top_10": "30"}},
                     "coingecko_coin_id": "good"},
            "pools": [pool(2_000_000, 24 * 400)]}
    r = analyze("addr", data)
    assert r.verdict == GREEN
    assert {"mint_off", "freeze_off", "liq_ok", "age_ok", "top10_ok", "cg_listed"} <= keys(r)


def test_fresh_rug_shape_is_red():
    data = {"info": {"name": "Rug", "symbol": "R", "mint_authority": "yes", "freeze_authority": "yes",
                     "holders": {"count": 40, "distribution_percentage": {"top_10": "95"}},
                     "developer_holding_percentage": "45"},
            "pools": [pool(3_000, 0.3, buys=5, sells=40, h24=-70)]}
    r = analyze("addr", data)
    assert r.verdict == RED
    assert {"mint_on", "freeze_on", "liq_tiny", "age_new", "top10_high", "dev_holds",
            "few_holders", "sell_pressure", "dump_24h"} <= keys(r)
    assert r.findings[0].level == RED  # reds are listed first


def test_young_token_with_ok_liquidity_is_yellow():
    data = {"info": {"name": "Young", "symbol": "Y", "mint_authority": "no", "freeze_authority": "no"},
            "pools": [pool(150_000, 24 * 3)]}
    assert analyze("addr", data).verdict == YELLOW


def test_no_pool_is_red_and_renders_both_languages():
    r = analyze("addr", {"info": {"name": "X", "symbol": "X"}, "pools": []})
    assert r.verdict == RED and "no_pool" in keys(r)
    assert "High risk" in render(r, "en")
    assert "Risiko tinggi" in render(r, "id")


def test_minutes_wording_for_brand_new_pool():
    r = analyze("addr", {"info": {"name": "N", "symbol": "N"}, "pools": [pool(20_000, 0.25)]})
    assert "15 minutes" in render(r, "en")
    assert "15 menit" in render(r, "id")


def chain(mint=None, freeze=None, **ext):
    return {"is_mint": True, "mint_authority": mint, "freeze_authority": freeze, "extensions": ext}


def test_onchain_authority_overrides_indexer():
    data = {"info": {"name": "A", "symbol": "A", "mint_authority": "no", "freeze_authority": "no"},
            "pools": [pool(500_000, 24 * 90)], "chain": chain(mint="Creator111")}
    r = analyze("addr", data)
    assert "mint_on" in keys(r) and r.verdict == RED


def test_token2022_traps_are_flagged():
    data = {"info": {"name": "T", "symbol": "T"}, "pools": [pool(500_000, 24 * 90)],
            "chain": chain(permanentDelegate={"delegate": "Evil111"},
                           transferFeeConfig={"newerTransferFee": {"transferFeeBasisPoints": 1000},
                                              "transferFeeConfigAuthority": "Evil111"},
                           transferHook={"programId": "Hook111"})}
    r = analyze("addr", data)
    assert {"perm_delegate", "transfer_fee", "transfer_hook"} <= keys(r)
    assert r.verdict == RED
    assert "10% fee" in render(r, "en")


def test_listed_stablecoin_delegate_is_only_a_warning():
    data = {"info": {"name": "USD", "symbol": "USD", "coingecko_coin_id": "usd"},
            "pools": [pool(5_000_000, 24 * 300)],
            "chain": chain(permanentDelegate={"delegate": "Issuer"},
                           transferFeeConfig={"newerTransferFee": {"transferFeeBasisPoints": 0},
                                              "transferFeeConfigAuthority": "Issuer"})}
    r = analyze("addr", data)
    lv = {f.key: f.level for f in r.findings}
    assert lv["perm_delegate"] == YELLOW and lv["fee_switch"] == YELLOW


def test_issuer_stablecoin_is_explained_not_red():
    data = {"info": {"name": "USDC", "symbol": "USDC", "coingecko_coin_id": "usd-coin",
                     "holders": {"distribution_percentage": {"top_10": "90"}}},
            "pools": [pool(50_000_000, 24 * 900) | {"token_price_usd": "1.0001"}],
            "chain": chain(mint="Issuer", freeze="Issuer")}
    r = analyze("EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", data)
    assert "stable_issuer" in keys(r) and "mint_on" not in keys(r)
    assert r.verdict == YELLOW
