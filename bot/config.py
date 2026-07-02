import os

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ADMIN_USER_ID = int(os.environ.get("ADMIN_USER_ID", "0"))
DB_PATH = os.path.join(os.path.dirname(__file__), "data", "bot.db")
FLASK_PORT = 5000
CHECK_INTERVAL_MINUTES = 60
