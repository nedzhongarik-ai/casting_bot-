import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = (os.getenv("BOT_TOKEN") or "").strip()
if not BOT_TOKEN:
    raise ValueError("Не указан BOT_TOKEN в переменных окружения или файле .env")

raw_admins = (os.getenv("ADMIN_IDS") or "5120591607").strip()
ADMIN_IDS: set[int] = {
    int(item.strip())
    for item in raw_admins.split(",")
    if item.strip().isdigit()
}
if not ADMIN_IDS:
    raise ValueError("Не указан ни один корректный ID в ADMIN_IDS")

raw_target = (os.getenv("TARGET_CHAT_ID") or "").strip()
TARGET_CHAT_ID: int | None = None
if raw_target and raw_target.lstrip("-").isdigit():
    TARGET_CHAT_ID = int(raw_target)

default_db = "/app/data/brief_bot.db" if os.path.isdir("/app") else "brief_bot.db"
DB_PATH: str = (os.getenv("DB_PATH") or default_db).strip() or default_db
