"""
ClauseWise Telegram Bot — entry point.

Run with:
    cd telegram_bot
    python bot.py

Requires:
    BOT_TOKEN   — from @BotFather
    BACKEND_URL — e.g. http://localhost:8000  (or your ngrok URL)
"""

import logging
import os
import sys

from dotenv import load_dotenv
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

# Load .env from the telegram_bot directory (never touches backend/.env)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

from handlers.start import start, button_callback
from handlers.analysis import handle_document, set_backend_url

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    bot_token   = os.getenv("BOT_TOKEN", "").strip()
    backend_url = os.getenv("BACKEND_URL", "http://localhost:8000").strip()

    if not bot_token:
        logger.error("BOT_TOKEN is not set. Add it to telegram_bot/.env and try again.")
        sys.exit(1)

    # Give the analysis handler its backend URL without a global import cycle
    set_backend_url(backend_url)
    logger.info("Backend URL: %s", backend_url)

    app = Application.builder().token(bot_token).build()

    # ── Command handlers ──────────────────────────────────────────────────────
    app.add_handler(CommandHandler("start", start))

    # ── Inline button handler ─────────────────────────────────────────────────
    app.add_handler(CallbackQueryHandler(button_callback))

    # ── Document (file) handler — fires only for actual file attachments ───────
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))

    logger.info("ClauseWise bot is polling…  Press Ctrl+C to stop.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
