"""Справочник институтов СФУ.

Таблица ``institutes`` — верхний уровень иерархии
«институт → курс → группа» (см. docs/database_schema.md, §3.2).
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.models.base import Base

if TYPE_CHECKING:
    from src.database.models.course import Course


class Institute(Base):
    """Институт: полное название и аббревиатура для кнопок бота."""

    __tablename__ = "institutes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    short_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("true"),
    )

    courses: Mapped[list["Course"]] = relationship(
        back_populates="institute",
        lazy="selectin",
    )
