"""Stateless Telegram handler: works the same for webhook (Vercel) and local polling."""
from __future__ import annotations

import logging
import os
import re

import httpx

from .analyze import analyze
from .data import TokenNotFound, fetch_token
from .i18n import render, t

log = logging.getLogger("tokencheck.telegram")
# httpx logs full request URLs at INFO, and Telegram URLs contain the bot token.
logging.getLogger("httpx").setLevel(logging.WARNING)
ADDR = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")


def _api(method: str) -> str:
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}"


async def call(method: str, **payload) -> dict:
    async with httpx.AsyncClient() as c:
        r = await c.post(_api(method), json=payload, timeout=20)
    data = r.json()
    if not data.get("ok"):
        log.warning("%s failed: %s", method, data.get("description"))
    return data


def default_lang(user: dict | None) -> str:
    code = (user or {}).get("language_code") or ""
    return "id" if code.startswith(("id", "ms")) else "en"


def public_base() -> str | None:
    return os.getenv("PUBLIC_BASE_URL")


def keyboard(address: str, lang: str) -> dict:
    other = "en" if lang == "id" else "id"
    rows = [[
        {"text": t(lang, "btn_chart"), "url": f"https://www.geckoterminal.com/solana/tokens/{address}"},
        {"text": t(lang, "btn_swap"), "url": f"https://jup.ag/swap/SOL-{address}"},
    ]]
    base = public_base()
    if base:
        blink = f"https://dial.to/?action=solana-action:{base}/api/actions/check/{address}"
        rows.append([{"text": t(lang, "btn_blink"), "url": blink}])
    rows.append([{"text": "🇬🇧 English" if other == "en" else "🇮🇩 Indonesia",
                  "callback_data": f"l:{other}:{address}"}])
    return {"inline_keyboard": rows}


async def report_text(address: str, lang: str) -> str:
    return render(analyze(address, await fetch_token(address)), lang)


async def handle_update(update: dict) -> None:
    if "callback_query" in update:
        await _on_callback(update["callback_query"])
        return
    msg = update.get("message") or {}
    text = msg.get("text") or ""
    chat = (msg.get("chat") or {}).get("id")
    if not chat or not text:
        return
    lang = default_lang(msg.get("from"))
    if text.startswith("/start") or text.startswith("/help"):
        await call("sendMessage", chat_id=chat, text=t(lang, "start"), parse_mode="Markdown")
        return
    if text.startswith("/lang"):
        other = "en" if lang == "id" else "id"
        await call("sendMessage", chat_id=chat, text=t(other, "start"), parse_mode="Markdown")
        return
    m = ADDR.search(text)
    if not m:
        await call("sendMessage", chat_id=chat, text=t(lang, "bad_addr"))
        return
    address = m.group(0)
    sent = await call("sendMessage", chat_id=chat, text=t(lang, "checking"))
    mid = (sent.get("result") or {}).get("message_id")
    try:
        body = await report_text(address, lang)
        await call("editMessageText", chat_id=chat, message_id=mid, text=body, parse_mode="Markdown",
                   reply_markup=keyboard(address, lang), disable_web_page_preview=True)
    except TokenNotFound:
        await call("editMessageText", chat_id=chat, message_id=mid, text=t(lang, "not_found"))
    except Exception:  # noqa: BLE001 - friendly message to the user, details to the log
        log.exception("check failed for %s", address)
        await call("editMessageText", chat_id=chat, message_id=mid, text=t(lang, "error"))


async def _on_callback(q: dict) -> None:
    await call("answerCallbackQuery", callback_query_id=q["id"])
    parts = (q.get("data") or "").split(":")
    if len(parts) != 3 or parts[0] != "l":
        return
    _, lang, address = parts
    msg = q.get("message") or {}
    try:
        body = await report_text(address, lang)
    except Exception:  # noqa: BLE001
        log.exception("language switch failed")
        return
    await call("editMessageText", chat_id=msg["chat"]["id"], message_id=msg["message_id"], text=body,
               parse_mode="Markdown", reply_markup=keyboard(address, lang), disable_web_page_preview=True)
