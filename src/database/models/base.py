"""Базовый класс моделей SQLAlchemy.

Все модели проекта наследуются от ``Base``. Импорт пакета
``src.database.models`` регистрирует таблицы в ``Base.metadata`` — по этому
объекту Alembic сравнивает модели с базой при автогенерации миграций.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Общая декларативная база для всех моделей проекта."""
