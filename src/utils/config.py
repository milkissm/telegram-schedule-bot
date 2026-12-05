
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

    if value is None or not value.strip():
        raise RuntimeError(f"Не задана переменная {name} в .env")

    return value.strip()


# ==========================================
# Переменные окружения (К2)
# ==========================================

BOT_TOKEN = get_required_env("BOT_TOKEN")

DATABASE_URL = get_required_env("DATABASE_URL")

try:
    ADMIN_IDS = [
        int(admin_id.strip())
        for admin_id in get_required_env("ADMIN_IDS").split(",")
    ]
except ValueError as error:
    raise RuntimeError(
        "Переменная ADMIN_IDS должна содержать ID через запятую"
    ) from error

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").strip() or "INFO"

try:
    DEFAULT_REMINDER_MINUTES = int(
        os.getenv("DEFAULT_REMINDER_MINUTES", "15")
    )
except ValueError as error:
    raise RuntimeError(
        "DEFAULT_REMINDER_MINUTES должно быть целым числом"
    ) from error

TIMEZONE = (
    os.getenv("TIMEZONE", "Asia/Krasnoyarsk").strip()
    or "Asia/Krasnoyarsk"
)


# ==========================================
# Константы приложения (К3)
# ==========================================

DAYS_OF_WEEK = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб"]

REMINDER_DATETIME_FORMAT = "%d.%m.%Y %H:%M"

MAX_MESSAGE_LENGTH = 4096
