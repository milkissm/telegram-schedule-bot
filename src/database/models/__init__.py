"""SQLAlchemy-модели проекта.

Импорт любой модели в этом пакете регистрирует её таблицу в
``Base.metadata``. Именно поэтому Alembic импортирует пакет целиком:
модели, не попавшие в импорт, автогенерация не увидит.
"""

from src.database.models.base import Base
from src.database.models.course import Course
from src.database.models.group import Group
from src.database.models.homework import Homework
from src.database.models.institute import Institute
from src.database.models.note import Note
from src.database.models.reminder import Reminder
from src.database.models.schedule import Schedule
from src.database.models.settings import Settings
from src.database.models.user import User

__all__ = [
    "Base",
    "Course",
    "Group",
    "Homework",
    "Institute",
    "Note",
    "Reminder",
    "Schedule",
    "Settings",
    "User",
]
