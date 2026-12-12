"""Инициализация базы данных: применение миграций Alembic.

Запуск из корня проекта:

    python -m scripts.init_db

Скрипт идемпотентен: повторный запуск ничего не меняет, если схема уже
обновлена до последней ревизии. Роль и саму базу он не создаёт — это ручной
шаг из задачи 02.01, потому что для CREATE ROLE нужны права суперпользователя.
"""

import asyncio
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import InterfaceError, OperationalError

from src.database.connection import engine

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def build_alembic_config() -> Config:
    """Собирает конфиг Alembic с абсолютными путями.

    Абсолютные пути нужны, чтобы скрипт работал при запуске из любой папки,
    а не только из корня проекта.
    """

    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(PROJECT_ROOT / "migrations"))
    config.set_main_option("prepend_sys_path", str(PROJECT_ROOT))
    return config


async def read_state() -> tuple[str | None, list[str]]:
    """Возвращает текущую ревизию и список таблиц в схеме public."""

    async with engine.connect() as connection:
        has_version_table = await connection.scalar(
            text("SELECT to_regclass('public.alembic_version') IS NOT NULL")
        )

        revision = None
        if has_version_table:
            revision = await connection.scalar(text("SELECT version_num FROM alembic_version"))

        result = await connection.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
        )
        tables = list(result.scalars())

    await engine.dispose()
    return revision, tables


def main() -> int:
    config = build_alembic_config()

    try:
        command.upgrade(config, "head")
    except (OperationalError, InterfaceError, OSError) as error:
        print("Не удалось подключиться к базе и применить миграции.")
        print("Проверьте, что служба PostgreSQL запущена, а DATABASE_URL в .env верен.")
        print(f"Причина: {error}")
        return 1

    revision, tables = asyncio.run(read_state())

    print()
    print(f"Текущая ревизия: {revision or 'нет (миграции ещё не созданы)'}")
    print(f"Таблиц в схеме public: {len(tables)}")
    if tables:
        print("Таблицы: " + ", ".join(tables))

    return 0


if __name__ == "__main__":
    sys.exit(main())
