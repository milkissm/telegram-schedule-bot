
import os
from pathlib import Path

from dotenv import load_dotenv


# Путь к корневой директории проекта
BASE_DIR = Path(__file__).resolve().parents[2]

# Загрузка переменных окружения из .env
load_dotenv(BASE_DIR / ".env")


def get_required_env(name: str) -> str:
    """Получает обязательную переменную окружения."""
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"Не задана переменная {name} в .env")

    return value


# ==========================================
# Переменные окружения (ровно 6)
# ==========================================

BOT_TOKEN = get_required_env("BOT_TOKEN")

ADMIN_IDS = [
    int(admin_id.strip())
    for admin_id in get_required_env("ADMIN_IDS").split(",")
    if admin_id.strip()
]

DB_HOST = get_required_env("DB_HOST")

DB_NAME = get_required_env("DB_NAME")

DB_USER = get_required_env("DB_USER")

DB_PASSWORD = get_required_env("DB_PASSWORD")


# ==========================================
# Константы приложения
# ==========================================

DB_PORT = 5432

DAYS_OF_WEEK = (
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
)

REMINDER_DATETIME_FORMAT = "%d.%m.%Y %H:%M"

MAX_MESSAGE_LENGTH = 4096
