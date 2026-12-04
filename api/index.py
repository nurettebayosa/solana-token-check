"""Web entry point (Vercel serverless or `uvicorn api.index:app`).

/telegram/webhook          Telegram updates (protected by a secret header)
/actions.json              Solana Actions discovery
/api/actions/check/{mint}  Blink: GET card, POST buy transaction
"""
import hmac
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse  # noqa: E402

from tokencheck.actions import ACTION_HEADERS, action_card, actions_json, buy_transaction  # noqa: E402
from tokencheck.blink_page import render_blink_page  # noqa: E402
from tokencheck.data import TokenNotFound  # noqa: E402
from tokencheck.telegram import handle_update  # noqa: E402

app = FastAPI(title="Token Check", docs_url=None, redoc_url=None)


def base_url(request: Request) -> str:
    return os.getenv("PUBLIC_BASE_URL") or str(request.base_url).rstrip("/")


def aj(body, status=200):
    return JSONResponse(body, status_code=status, headers=ACTION_HEADERS)


@app.get("/")
async def home():
    return RedirectResponse("https://t.me/aureliaahoneytoken_bot")


@app.post("/telegram/webhook")
async def telegram_webhook(request: Request):
    secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    got = request.headers.get("x-telegram-bot-api-secret-token", "")
    if not secret or not hmac.compare_digest(secret, got):
        return JSONResponse({"ok": False}, status_code=403)
    await handle_update(await request.json())
    return {"ok": True}


@app.get("/actions.json")
async def actions_discovery():
    return aj(actions_json())


@app.options("/{path:path}")
async def preflight(path: str):
    return aj({})


@app.get("/api/actions/check/{mint}")
async def blink_get(mint: str, request: Request, lang: str = "en"):
    try:
        return aj(await action_card(mint, base_url(request), "id" if lang == "id" else "en"))
    except TokenNotFound:
        return aj({"message": "Token not found on any Solana exchange."}, 404)


@app.get("/blink/{mint}", response_class=HTMLResponse)
async def blink_page(mint: str, request: Request, lang: str = "en"):
    base = base_url(request)
    try:
        card = await action_card(mint, base, "id" if lang == "id" else "en")
    except TokenNotFound:
        return HTMLResponse("<p>Token not found on any Solana exchange.</p>", status_code=404)
    return HTMLResponse(render_blink_page(card, f"{base}/api/actions/check/{mint}"))


@app.post("/api/actions/check/{mint}")
async def blink_post(mint: str, request: Request, amount: float = 0.05):
    body = await request.json()
    account = (body or {}).get("account")
    if not account:
        return aj({"message": "Missing wallet account."}, 400)
    try:
        return aj(await buy_transaction(mint, account, amount))
    except ValueError as e:
        return aj({"message": str(e)}, 400)
    except Exception:  # noqa: BLE001
        return aj({"message": "Could not build the swap right now. Try again in a minute."}, 502)
