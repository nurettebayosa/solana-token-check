"""Run the bot locally with long polling (production uses the webhook in api/index.py)."""
import asyncio
import logging
import os

import httpx

from tokencheck.telegram import _api, handle_update

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # keeps the bot token out of logs


def load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


async def main():
    load_env()
    if not os.getenv("TELEGRAM_BOT_TOKEN"):
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in .env (get one from @BotFather).")
    async with httpx.AsyncClient() as c:
        await c.post(_api("deleteWebhook"))
        offset = 0
        logging.info("polling…")
        while True:
            r = await c.get(_api("getUpdates"), params={"offset": offset, "timeout": 30}, timeout=40)
            for u in r.json().get("result", []):
                offset = u["update_id"] + 1
                asyncio.create_task(handle_update(u))


if __name__ == "__main__":
    asyncio.run(main())
