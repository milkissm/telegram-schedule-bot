"""Model of the bot's global study settings."""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, SmallInteger, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database.models.base import Base


class Settings(Base):
    """Global state of the bot's study process."""

    __tablename__ = "settings"

    __table_args__ = (
        CheckConstraint("id = 1", name="ck_settings_singleton"),
        CheckConstraint(
            "week_number IN (1, 2)",
            name="ck_settings_week_number",
        ),
    )

    id: Mapped[int] = mapped_column(
        SmallInteger,
        primary_key=True,
        autoincrement=False,
    )

    week_number: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    week_start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
