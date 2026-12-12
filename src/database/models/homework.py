"""Домашние задания пользователей.

Таблица ``homework`` (см. docs/database_schema.md, §3.8).
Задание личное: общего задания на группу модель не предусматривает (US-10).
"""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from src.database.models.base import Base


class Homework(Base):
    """Домашнее задание: владелец, предмет, описание и срок сдачи."""

    __tablename__ = "homework"
    __table_args__ = (Index("ix_homework_user_due", "user_id", "due_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_completed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("false"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
