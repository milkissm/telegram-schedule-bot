"""Занятия в расписании.

Таблица ``schedule`` (см. docs/database_schema.md, §3.5). Одна строка:
одно занятие одной группы в конкретную неделю, день и пару.
"""

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.database.models.base import Base


class Schedule(Base):
    """Занятие: группа, неделя, день, номер пары и данные пары."""

    __tablename__ = "schedule"
    __table_args__ = (
        UniqueConstraint(
            "group_id",
            "week",
            "day_of_week",
            "pair_number",
            name="uq_schedule_slot",
        ),
        CheckConstraint("week BETWEEN 1 AND 2", name="ck_schedule_week"),
        CheckConstraint(
            "day_of_week BETWEEN 1 AND 6",
            name="ck_schedule_day_of_week",
        ),
        CheckConstraint(
            "pair_number BETWEEN 1 AND 8",
            name="ck_schedule_pair_number",
        ),
        Index("ix_schedule_group_subject", "group_id", "subject"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=False,
    )
    week: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    day_of_week: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    pair_number: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    teacher: Mapped[str | None] = mapped_column(String(255), nullable=True)
    room: Mapped[str | None] = mapped_column(String(50), nullable=True)
    building: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lesson_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
