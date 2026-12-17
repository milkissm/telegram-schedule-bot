"""Справочник курсов обучения внутри института.

Таблица ``courses`` — средний уровень иерархии
«институт → курс → группа» (см. docs/database_schema.md, §3.3).
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.models.base import Base

if TYPE_CHECKING:
    from src.database.models.group import Group
    from src.database.models.institute import Institute


class Course(Base):
    """Курс обучения: институт + уровень образования + номер курса."""

    __tablename__ = "courses"
    __table_args__ = (
        UniqueConstraint("institute_id", "degree_level", "course_number"),
        CheckConstraint(
            "degree_level IN ('bachelor', 'master', 'specialist')",
            name="ck_courses_degree_level",
        ),
        CheckConstraint(
            "course_number BETWEEN 1 AND 6",
            name="ck_courses_course_number",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    institute_id: Mapped[int] = mapped_column(
        ForeignKey("institutes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    degree_level: Mapped[str] = mapped_column(String(20), nullable=False)
    course_number: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    institute: Mapped["Institute"] = relationship(
        back_populates="courses",
        lazy="selectin",
    )
    groups: Mapped[list["Group"]] = relationship(
        back_populates="course",
        lazy="selectin",
    )
