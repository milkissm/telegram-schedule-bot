"""Базовый класс моделей базы данных."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Базовый класс для всех моделей SQLAlchemy."""


from src.database.models.settings import Settings