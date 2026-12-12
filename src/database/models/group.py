"""Справочник учебных групп и подгрупп.

Таблица ``groups`` — нижний уровень иерархии
«институт → курс → группа» (см. docs/database_schema.md, §3.4).
Группа с двумя подгруппами хранится двумя строками.
"""

from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.models.base import Base

if TYPE_CHECKING:
    from src.database.models.course import Course


class Group(Base):
    """Учебная группа: название без подгруппы и номер подгруппы."""

    __tablename__ = "groups"
    __table_args__ = (
        UniqueConstraint("course_id", "name", "subgroup"),
        CheckConstraint("subgroup BETWEEN 1 AND 2", name="ck_groups_subgroup"),
        Index("ix_groups_course_name", "course_id", "name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    subgroup: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("true"),
    )

    course: Mapped["Course"] = relationship(
        back_populates="groups",
        lazy="selectin",
    )
