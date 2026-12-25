"""Запросы к базе данных для расписания и справочников."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import Course, Group, Institute, Schedule

if TYPE_CHECKING:
    from src.parsers.excel_parser import ParsedLesson


async def get_institute_by_short_name(
    session: AsyncSession,
    short_name: str,
) -> Institute | None:
    """Находит институт по аббревиатуре из шапки файла."""

    return await session.scalar(select(Institute).where(Institute.short_name == short_name))


async def get_or_create_course(
    session: AsyncSession,
    institute_id: int,
    degree_level: str,
    course_number: int,
) -> tuple[Course, bool]:
    """Возвращает курс института или создаёт его.

    Второй элемент результата равен True, если запись была создана.
    """

    course = await session.scalar(
        select(Course).where(
            Course.institute_id == institute_id,
            Course.degree_level == degree_level,
            Course.course_number == course_number,
        )
    )
    if course is not None:
        return course, False

    course = Course(
        institute_id=institute_id,
        degree_level=degree_level,
        course_number=course_number,
    )
    session.add(course)
    await session.flush()
    return course, True


async def get_or_create_group(
    session: AsyncSession,
    course_id: int,
    name: str,
    subgroup: int,
) -> tuple[Group, bool]:
    """Возвращает группу курса или создаёт её.

    Второй элемент результата равен True, если запись была создана.
    """

    group = await session.scalar(
        select(Group).where(
            Group.course_id == course_id,
            Group.name == name,
            Group.subgroup == subgroup,
        )
    )
    if group is not None:
        return group, False

    group = Group(
        course_id=course_id,
        name=name,
        subgroup=subgroup,
    )
    session.add(group)
    await session.flush()
    return group, True


async def replace_group_schedule(
    session: AsyncSession,
    group_id: int,
    lessons: Sequence[ParsedLesson],
) -> int:
    """Полностью заменяет расписание группы новыми занятиями.

    Старые занятия удаляются запросом DELETE до вставки новых, чтобы не
    нарушить уникальность слота в пределах одной транзакции. Коммит выполняет
    вызывающий код. Возвращает количество вставленных занятий.
    """

    await session.execute(delete(Schedule).where(Schedule.group_id == group_id))

    rows = [
        Schedule(
            group_id=group_id,
            week=lesson.week,
            day_of_week=lesson.day_of_week,
            pair_number=lesson.pair_number,
            subject=lesson.subject,
            teacher=lesson.teacher,
            room=lesson.room,
            building=lesson.building,
            lesson_type=lesson.lesson_type,
        )
        for lesson in lessons
    ]
    session.add_all(rows)
    await session.flush()
    return len(rows)
