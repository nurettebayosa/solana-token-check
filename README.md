# Token Check: a Solana token safety bot for Telegram

Paste a Solana token address into [@aureliaahoneytoken_bot](https://t.me/aureliaahoneytoken_bot) and get a plain-language risk verdict in a few seconds: 🟢 no major red flags, 🟡 be careful, 🔴 high risk. Each verdict comes with the reasons behind it, in English or Bahasa Indonesia.

Every result also has a shareable **Solana Blink** (a Solana Action). It shows the same verdict as a card, with buy buttons that are **switched off when the token is high risk**. Any Blink-aware client can render it from `/actions.json`. The bot also hosts its own Blink page at `/blink/{mint}`, so the link keeps working when third-party Blink viewers are offline: open it in a wallet browser (Phantom, Solflare, Backpack) and the buy is signed by your own wallet.

Built for the CoinGecko × Superteam "Long Tail" hackathon (Consumer Apps track).

**Demo video (2 min):** [token_check_demo.mp4](https://github.com/nurettebayosa/solana-token-check/releases/download/v1.0/token_check_demo.mp4) · **Try it:** [@aureliaahoneytoken_bot](https://t.me/aureliaahoneytoken_bot) · **Blink:** `https://aurelia-token-check.vercel.app/blink/<token address>`

## Why

Most people who lose money on new Solana tokens never read the mint account. The questions that matter can be answered from public data:

- Can someone still print or freeze the token?
- Is there enough liquidity to sell?
- How old is the pool?
- Who holds the supply?
- Is anyone dumping right now?

The answers are scattered across explorers and dashboards, though. This bot collects them in one message, written for someone who has never heard the words "mint authority".

## What it checks

| Check | Source | Red flag |
|---|---|---|
| Mint authority | Solana RPC (mint account) | anyone can still print tokens |
| Freeze authority | Solana RPC | anyone can freeze your balance |
| Token-2022 permanent delegate | Solana RPC | someone can move tokens out of any wallet |
| Token-2022 transfer fee | Solana RPC | fee of 5% or more, or a fee that can be switched on |
| Token-2022 transfer hook, non-transferable, default-frozen | Solana RPC | custom code runs on every transfer, or new accounts start frozen |
| Liquidity | CoinGecko onchain API (pools) | under $10k |
| Pool age | CoinGecko onchain API | under 24 hours |
| Top 10 holders, developer holding, holder count | CoinGecko onchain API (token info) | top 10 hold 80% or more |
| Buy/sell pressure (1h), 24h price change | CoinGecko onchain API | sells more than 2× buys, or a drop of 50% or more |
| CoinGecko listing, known stablecoin issuers | CoinGecko onchain API | — (context, not a penalty) |

The authorities are read straight from the chain, so the most important checks do not depend on an indexer being up to date.

Stablecoins such as USDC and PYUSD keep mint and freeze rights by design. The bot explains this instead of calling them scams.

## Architecture

```
Telegram ──webhook──▶ FastAPI on Vercel ──▶ tokencheck/
Wallets / Blink    ──▶ /api/actions/check/{mint}     ├─ data.py      CoinGecko onchain API (cached, retries on 429)
                                                     ├─ onchain.py   getAccountInfo (jsonParsed) for the mint
                                                     ├─ analyze.py   findings + verdict, pure function, unit tested
                                                     ├─ i18n.py      EN / ID text
                                                     ├─ telegram.py  stateless update handler
                                                     └─ actions.py   Solana Actions (Blink) + Jupiter swap
```

- **Stateless.** The same `handle_update` runs on the Vercel webhook and in the local polling runner (`bot.py`).
- **Guarded buys.** `POST /api/actions/check/{mint}` runs the full check again before it asks Jupiter for a swap transaction. A 🔴 token is refused even if someone calls the endpoint directly. The bot never holds keys: the wallet signs.
- **Webhook auth.** Telegram's `secret_token` header is compared in constant time.

## Run it yourself

```bash
pip install -r requirements.txt
cp .env.example .env          # fill TELEGRAM_BOT_TOKEN; CoinGecko key optional
python bot.py                 # long polling, good for local testing
uvicorn app:app --port 8000   # web: /actions.json, /api/actions/check/{mint}, /blink/{mint}, /telegram/webhook
python -m pytest -q
```

Environment variables:

| Name | Purpose |
|---|---|
| `TELEGRAM_BOT_TOKEN` | from @BotFather |
| `TELEGRAM_WEBHOOK_SECRET` | random string, also passed to `setWebhook` as `secret_token` |
| `PUBLIC_BASE_URL` | public URL of the deployment; enables the Blink button in Telegram |
| `COINGECKO_PRO_API_KEY` / `COINGECKO_DEMO_API_KEY` | optional; without them the public endpoint is used |
| `SOLANA_RPC_URL` | optional; defaults to mainnet-beta |

## Limits

- A 🟢 verdict means none of these checks failed. It is not a promise that the price will go up, and it is not financial advice.
- Holder data comes from an indexer and can lag for very new tokens. Authorities and Token-2022 extensions are always read live.
- Solana only.

## License

MIT
