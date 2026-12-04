"""Plain-language messages in English and Indonesian."""
from __future__ import annotations

from .analyze import GREEN, RED, YELLOW, Report

ICON = {RED: "🔴", YELLOW: "🟡", GREEN: "🟢"}


def usd(x: float) -> str:
    if x >= 1_000_000:
        return f"${x / 1_000_000:.1f}M"
    if x >= 1_000:
        return f"${x / 1_000:.0f}K"
    return f"${x:,.0f}"


def price(x: float | None) -> str:
    if x is None:
        return "?"
    if x >= 1:
        return f"${x:,.2f}"
    return f"${x:.8f}".rstrip("0")


T = {
    "en": {
        "verdict_red": "🔴 *High risk.* Read the red points before you buy anything.",
        "verdict_yellow": "🟡 *Be careful.* Not an obvious scam, but there are warning signs.",
        "verdict_green": "🟢 *No major red flags found.* Still only buy what you can afford to lose.",
        "mint_on": "The creator can still *print new tokens* at any time, which can make yours worth less.",
        "mint_off": "Nobody can print new tokens (mint is locked).",
        "freeze_on": "The creator can *freeze your tokens* so you can't sell them.",
        "freeze_off": "Nobody can freeze your tokens.",
        "stable_issuer": "This is an issuer-backed *stablecoin*. The issuer can print and freeze tokens, which is normal for USDC, USDT and PYUSD: you are trusting the company behind it.",
        "perm_delegate": "A *permanent delegate* is set: one wallet can move or burn tokens from *your* wallet without asking (common for regulated stablecoins, dangerous anywhere else).",
        "transfer_fee": "Every transfer of this token pays a *{pct:g}% fee* to the creator.",
        "fee_switch": "There is no transfer fee today, but the creator can *switch one on* later.",
        "transfer_hook": "Custom code runs on every transfer. It could be used to block selling.",
        "non_transferable": "This token *cannot be transferred or sold* at all.",
        "default_frozen": "New wallets holding this token start *frozen* until the creator unlocks them.",
        "honeypot": "This looks like a *honeypot*: buying works, selling may not.",
        "liq_tiny": "Only {usd} of money in the trading pools. Selling even a little could crash the price or fail.",
        "liq_low": "Trading pools hold {usd}. Fine for small trades, risky for big ones.",
        "liq_ok": "Trading pools hold {usd}, enough to buy and sell normally.",
        "age_new": "Trading started only {when} ago. Most rug pulls happen in the first day.",
        "age_week": "Trading started {days:.0f} days ago. Still very young.",
        "age_ok": "Trading has run for {days:.0f} days.",
        "top10_high": "The 10 biggest wallets hold {pct:.0f}% of all tokens. A few people can dump on everyone else.",
        "top10_mid": "The 10 biggest wallets hold {pct:.0f}% of all tokens (some of this can be pools or exchanges).",
        "top10_ok": "Ownership is spread out: top 10 wallets hold {pct:.0f}%.",
        "dev_holds": "The creator's wallet still holds {pct:.0f}% of the supply.",
        "few_holders": "Only {n} wallets hold this token.",
        "sell_pressure": "In the last hour there were {sells} sells vs {buys} buys. People are leaving.",
        "dump_24h": "Price fell {pct:.0f}% in the last 24 hours.",
        "cg_listed": "Listed on CoinGecko.",
        "no_pool": "No trading pool found. You probably can't buy or sell it at all.",
        "head": "*{name}* ({symbol})\nPrice {price} · Liquidity {liq} · {pools} pool(s)",
        "footer": "Data: CoinGecko API · Not financial advice.",
        "start": ("Hi! Paste a *Solana token address* and I'll tell you in plain words whether it looks safe to buy.\n\n"
                  "Example:\n`JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN`\n\n"
                  "Tap 🇮🇩 under a result to read it in Bahasa Indonesia."),
        "bad_addr": "That doesn't look like a Solana token address. It should be 32–44 letters and numbers.",
        "not_found": "I couldn't find this token on any Solana exchange. Double-check the address, or it isn't tradable.",
        "error": "Something went wrong while fetching data. Please try again in a minute.",
        "checking": "Checking… 🔎",
        "lang_set": "Language: English.",
        "btn_chart": "📈 Chart",
        "btn_swap": "Swap on Jupiter",
        "btn_details": "🔍 Details",
        "btn_blink": "🔗 Share as Blink (safe buy)",
    },
    "id": {
        "verdict_red": "🔴 *Risiko tinggi.* Baca poin merah sebelum beli apa pun.",
        "verdict_yellow": "🟡 *Hati-hati.* Belum tentu scam, tapi ada tanda bahaya.",
        "verdict_green": "🟢 *Tidak ada tanda bahaya besar.* Tetap beli seperlunya, siap rugi.",
        "mint_on": "Pembuatnya masih bisa *mencetak token baru* kapan saja, bikin tokenmu makin tak bernilai.",
        "mint_off": "Tidak ada yang bisa mencetak token baru (mint terkunci).",
        "freeze_on": "Pembuatnya bisa *membekukan tokenmu* sehingga tidak bisa dijual.",
        "freeze_off": "Tidak ada yang bisa membekukan tokenmu.",
        "stable_issuer": "Ini *stablecoin* yang diterbitkan perusahaan. Penerbit bisa mencetak dan membekukan token, wajar untuk USDC, USDT dan PYUSD: kamu percaya pada perusahaan di baliknya.",
        "perm_delegate": "Ada *permanent delegate*: satu dompet bisa memindah atau membakar token dari dompetmu tanpa izin (wajar untuk stablecoin resmi, berbahaya untuk token lain).",
        "transfer_fee": "Setiap transfer token ini dipotong *{pct:g}%* untuk pembuatnya.",
        "fee_switch": "Sekarang belum ada potongan transfer, tapi pembuatnya bisa *menyalakannya* nanti.",
        "transfer_hook": "Ada kode khusus yang jalan di setiap transfer. Bisa dipakai untuk memblokir penjualan.",
        "non_transferable": "Token ini *tidak bisa dipindah atau dijual* sama sekali.",
        "default_frozen": "Dompet baru yang memegang token ini langsung *dibekukan* sampai pembuatnya membuka.",
        "honeypot": "Ini mirip *honeypot*: bisa beli, tapi belum tentu bisa jual.",
        "liq_tiny": "Uang di pool cuma {usd}. Jual sedikit saja bisa bikin harga anjlok atau gagal.",
        "liq_low": "Uang di pool {usd}. Aman untuk transaksi kecil, berisiko untuk yang besar.",
        "liq_ok": "Uang di pool {usd}, cukup untuk beli dan jual normal.",
        "age_new": "Baru diperdagangkan {when} lalu. Kebanyakan rug pull terjadi di hari pertama.",
        "age_week": "Baru diperdagangkan {days:.0f} hari lalu. Masih sangat muda.",
        "age_ok": "Sudah diperdagangkan {days:.0f} hari.",
        "top10_high": "10 dompet terbesar memegang {pct:.0f}% token. Segelintir orang bisa jual dan bikin harga jatuh.",
        "top10_mid": "10 dompet terbesar memegang {pct:.0f}% token (sebagian bisa jadi pool atau exchange).",
        "top10_ok": "Kepemilikan menyebar: 10 dompet terbesar pegang {pct:.0f}%.",
        "dev_holds": "Dompet pembuatnya masih memegang {pct:.0f}% suplai.",
        "few_holders": "Cuma {n} dompet yang memegang token ini.",
        "sell_pressure": "Sejam terakhir ada {sells} jual vs {buys} beli. Banyak yang kabur.",
        "dump_24h": "Harga turun {pct:.0f}% dalam 24 jam.",
        "cg_listed": "Terdaftar di CoinGecko.",
        "no_pool": "Tidak ada pool perdagangan. Kemungkinan tidak bisa dibeli atau dijual.",
        "head": "*{name}* ({symbol})\nHarga {price} · Likuiditas {liq} · {pools} pool",
        "footer": "Data: CoinGecko API · Bukan saran keuangan.",
        "start": ("Halo! Tempel *alamat token Solana*, nanti aku jelaskan dengan bahasa sederhana apakah aman dibeli.\n\n"
                  "Contoh:\n`JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN`\n\n"
                  "Ketuk 🇬🇧 di bawah hasil untuk membaca dalam English."),
        "bad_addr": "Sepertinya itu bukan alamat token Solana. Panjangnya 32–44 huruf dan angka.",
        "not_found": "Token ini tidak ditemukan di exchange Solana mana pun. Cek lagi alamatnya, atau memang belum bisa diperdagangkan.",
        "error": "Ada gangguan saat mengambil data. Coba lagi semenit lagi ya.",
        "checking": "Lagi dicek… 🔎",
        "lang_set": "Bahasa: Indonesia.",
        "btn_chart": "📈 Grafik",
        "btn_swap": "Swap di Jupiter",
        "btn_details": "🔍 Detail",
        "btn_blink": "🔗 Bagikan sebagai Blink (beli aman)",
    },
}


def t(lang: str, key: str, **kw) -> str:
    return T.get(lang, T["en"])[key].format(**kw)


def render(r: Report, lang: str = "en") -> str:
    lines = [
        t(lang, "head", name=r.name, symbol=r.symbol, price=price(r.price_usd),
          liq=usd(r.liquidity_usd), pools=r.pool_count),
        "",
        t(lang, f"verdict_{r.verdict}"),
        "",
    ]
    for f in r.findings:
        params = {k: (usd(v) if k == "usd" else v) for k, v in f.params.items()}
        if "hours" in params:
            h = params.pop("hours")
            unit = ("minutes", "hours") if lang == "en" else ("menit", "jam")
            params["when"] = f"{max(1, round(h * 60))} {unit[0]}" if h < 1 else f"{h:.0f} {unit[1]}"
        lines.append(f"{ICON[f.level]} {t(lang, f.key, **params)}")
    lines += ["", f"_{t(lang, 'footer')}_"]
    return "\n".join(lines)
