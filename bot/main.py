"""Entry point: language init → Flask keep-alive → bot polling."""
import logging
import sys
import threading

import telebot
from flask import Flask

import database as db
import handlers
import messages as M
import scheduler as sched
import settings_store as ss
from config import ADMIN_USER_ID, BOT_TOKEN, CHECK_INTERVAL_MINUTES, FLASK_PORT

# ── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ── Validate config ────────────────────────────────────────────────────────
if not BOT_TOKEN:
    logger.error("TELEGRAM_BOT_TOKEN is not set!")
    sys.exit(1)
if not ADMIN_USER_ID:
    logger.error("ADMIN_USER_ID is not set!")
    sys.exit(1)

# ── Flask keep-alive ──────────────────────────────────────────────────────
flask_app = Flask(__name__)


@flask_app.route("/")
def index():
    return "Outline VPN Bot is running! ✅", 200


@flask_app.route("/healthz")
def health():
    return "ok", 200


def run_flask():
    flask_app.run(host="0.0.0.0", port=FLASK_PORT, debug=False, use_reloader=False)


# ── Bot setup ──────────────────────────────────────────────────────────────
def main():
    # Restore saved language preference
    lang = ss.get_lang()
    M.set_lang(lang)
    logger.info(f"Language: {lang}")

    logger.info("Initializing database…")
    db.init_db()

    logger.info(f"Starting bot for admin: {ADMIN_USER_ID}")
    bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)
    handlers.register(bot)

    logger.info("Starting scheduler…")
    sched.start_scheduler(bot, ADMIN_USER_ID, CHECK_INTERVAL_MINUTES)

    logger.info(f"Starting Flask keep-alive on port {FLASK_PORT}…")
    threading.Thread(target=run_flask, daemon=True).start()

    logger.info("Bot polling started.")
    bot.infinity_polling(timeout=30, long_polling_timeout=30)


if __name__ == "__main__":
    main()
