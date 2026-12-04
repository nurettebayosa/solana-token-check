"""Telegram bot: paste a Solana token address, get a plain-language safety check."""
from __future__ import annotations

import asyncio
import logging
import os
import re

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from tokencheck.analyze import analyze
from tokencheck.data import TokenNotFound, fetch_token
from tokencheck.i18n import render, t

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("tokencheck")
logging.getLogger("httpx").setLevel(logging.WARNING)  # keep the bot token out of logs

ADDR = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")


def load_env(path: str = ".env") -> None:
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def lang_of(ctx: ContextTypes.DEFAULT_TYPE, update: Update) -> str:
    if "lang" in ctx.user_data:
        return ctx.user_data["lang"]
    code = (update.effective_user.language_code or "") if update.effective_user else ""
    return "id" if code.startswith(("id", "ms")) else "en"


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(t(lang_of(ctx, update), "start"), parse_mode=ParseMode.MARKDOWN)


async def lang(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    new = "en" if lang_of(ctx, update) == "id" else "id"
    ctx.user_data["lang"] = new
    await update.message.reply_text(t(new, "lang_set"))


def buttons(address: str, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang, "btn_chart"), url=f"https://www.geckoterminal.com/solana/tokens/{address}"),
        InlineKeyboardButton(t(lang, "btn_swap"), url=f"https://jup.ag/swap/SOL-{address}"),
    ]])


async def check(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    lg = lang_of(ctx, update)
    m = ADDR.search(update.message.text or "")
    if not m:
        await update.message.reply_text(t(lg, "bad_addr"))
        return
    address = m.group(0)
    note = await update.message.reply_text(t(lg, "checking"))
    try:
        report = analyze(address, await fetch_token(address))
        text = render(report, lg)
        await note.edit_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=buttons(address, lg),
                             disable_web_page_preview=True)
    except TokenNotFound:
        await note.edit_text(t(lg, "not_found"))
    except Exception:  # noqa: BLE001 - user gets a friendly message, details go to the log
        log.exception("check failed for %s", address)
        await note.edit_text(t(lg, "error"))


def main() -> None:
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in .env (get one from @BotFather).")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", start))
    app.add_handler(CommandHandler("lang", lang))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, check))
    log.info("bot running")
    asyncio.set_event_loop(asyncio.new_event_loop())  # Python 3.14 has no default loop
    app.run_polling()


if __name__ == "__main__":
    main()
