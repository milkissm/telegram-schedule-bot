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

DATABASE_URL = get_required_env("DATABASE_URL")


def get_bot_token() -> str:
    """Токен бота. Читается при вызове, а не при импорте модуля.

    Миграциям и скриптам инициализации БД токен не нужен: если требовать его
    на уровне импорта, `alembic` и `scripts/init_db.py` падают без .env бота.
    """

    return get_required_env("BOT_TOKEN")


def get_admin_ids() -> list[int]:
    """Список Telegram ID администраторов из переменной ADMIN_IDS."""

    try:
        return [int(admin_id.strip()) for admin_id in get_required_env("ADMIN_IDS").split(",")]
    except ValueError as error:
        raise RuntimeError("Переменная ADMIN_IDS должна содержать ID через запятую") from error


LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").strip() or "INFO"

try:
    DEFAULT_REMINDER_MINUTES = int(os.getenv("DEFAULT_REMINDER_MINUTES", "15"))
except ValueError as error:
    raise RuntimeError("DEFAULT_REMINDER_MINUTES должно быть целым числом") from error

TIMEZONE = os.getenv("TIMEZONE", "Asia/Krasnoyarsk").strip() or "Asia/Krasnoyarsk"


# ==========================================
# Константы приложения (К3)
# ==========================================

DAYS_OF_WEEK = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб"]

REMINDER_DATETIME_FORMAT = "%d.%m.%Y %H:%M"

MAX_MESSAGE_LENGTH = 4096
# ==========================================
# Константы ZIP-архивов (Эпик 4)
# ==========================================

MAX_ARCHIVE_SIZE_MB = 20
MAX_ARCHIVE_FILES = 50
MAX_UNPACKED_SIZE_MB = 200
ALLOWED_EXTENSIONS = (".xls", ".xlsx")
