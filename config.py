import os
from pathlib import Path

BASE_DIR = Path(__name__).resolve().parent

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "9169738655:AAFbVQTZ7T17PxhDArX71SuvUXsr623GIHY")
OWNER_ID = int(os.getenv("OWNER_ID", "9119686121") or 0)
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/bot.db")
WEBHOOK_URL = os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL")
PORT = int(os.getenv("PORT", "10000") or 10000)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

if not TELEGRAM_BOT_TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN is required")

Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
