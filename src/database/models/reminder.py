"""Напоминания пользователей о занятиях.

Таблица ``reminders`` (см. docs/database_schema.md, §3.6).
Логика планировщика и отправки сообщений сюда не входит.
"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.database.models.base import Base


class Reminder(Base):
    """Напоминание: пользователь, занятие и время до пары."""

    __tablename__ = "reminders"
    __table_args__ = (
        UniqueConstraint("user_id", "schedule_id"),
        Index("ix_reminders_user_active", "user_id", "is_active"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    schedule_id: Mapped[int] = mapped_column(
        ForeignKey("schedule.id", ondelete="CASCADE"),
        nullable=False,
    )
    remind_before: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("15"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("true"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
