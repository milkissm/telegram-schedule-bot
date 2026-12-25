"""Сохранение разобранного расписания в базу данных."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from src.database.repositories.schedule_repo import (
    get_institute_by_short_name,
    get_or_create_course,
    get_or_create_group,
    replace_group_schedule,
)

if TYPE_CHECKING:
    from src.parsers.excel_parser import ParsedLesson, ParsedStructure


class ScheduleSaveError(Exception):
    """Ошибка сохранения расписания в базу данных."""


@dataclass
class SaveStats:
    """Статистика сохранения расписания из одного файла."""

    lessons_loaded: int = 0
    groups_updated: int = 0
    new_groups: int = 0
    new_courses: int = 0


def _get_degree_level(group_name: str) -> str:
    """Определяет уровень образования по суффиксу названия группы."""

    name = group_name.strip().upper()

    if name.endswith("М"):
        return "master"
    if name.endswith(("Б", "БС", "БГ")):
        return "bachelor"
    return "specialist"


def _validate_lessons(lessons: list[ParsedLesson]) -> None:
    """Проверяет минимальные условия для записи занятий в таблицу schedule."""

    for lesson in lessons:
        if not lesson.subject or not lesson.subject.strip():
            raise ScheduleSaveError(
                f"Нельзя сохранить пустой предмет для группы {lesson.group_name}"
            )
        if lesson.week not in (1, 2):
            raise ScheduleSaveError(
                f"Недопустимая неделя {lesson.week} для группы {lesson.group_name}"
            )
        if lesson.day_of_week not in range(1, 7):
            raise ScheduleSaveError(
                f"Недопустимый день недели {lesson.day_of_week} для группы {lesson.group_name}"
            )
        if lesson.pair_number not in range(1, 9):
            raise ScheduleSaveError(
                f"Недопустимый номер пары {lesson.pair_number} для группы {lesson.group_name}"
            )


async def save_parsed_file(
    session: AsyncSession,
    parsed: ParsedStructure,
    lessons: list[ParsedLesson],
) -> SaveStats:
    """Сохраняет занятия файла и заменяет расписание затронутых групп.

    Институт должен уже существовать в справочнике. Курсы и группы создаются
    при необходимости. Группы, для которых в файле нет занятий, не меняются.
    Коммит и откат выполняет вызывающий код.
    """

    institute = await get_institute_by_short_name(session, parsed.institute_short_name)
    if institute is None:
        raise ScheduleSaveError(
            f"Институт '{parsed.institute_short_name}' отсутствует в справочнике"
        )

    _validate_lessons(lessons)
    course_number = int(parsed.course_number)

    grouped_lessons: dict[tuple[str, int], list[ParsedLesson]] = {}
    for lesson in lessons:
        key = (lesson.group_name, lesson.subgroup)
        grouped_lessons.setdefault(key, []).append(lesson)

    stats = SaveStats()
    courses: dict[tuple[int, str, int], int] = {}
    groups: dict[tuple[int, str, int], int] = {}

    for (group_name, subgroup), group_lessons in grouped_lessons.items():
        degree_level = _get_degree_level(group_name)

        course_key = (institute.id, degree_level, course_number)
        course_id = courses.get(course_key)
        if course_id is None:
            course, course_created = await get_or_create_course(
                session,
                institute.id,
                degree_level,
                course_number,
            )
            course_id = course.id
            courses[course_key] = course_id
            if course_created:
                stats.new_courses += 1

        group_key = (course_id, group_name, subgroup)
        group_id = groups.get(group_key)
        if group_id is None:
            group, group_created = await get_or_create_group(
                session,
                course_id,
                group_name,
                subgroup,
            )
            group_id = group.id
            groups[group_key] = group_id
            if group_created:
                stats.new_groups += 1

        loaded = await replace_group_schedule(session, group_id, group_lessons)
        stats.lessons_loaded += loaded
        stats.groups_updated += 1

    return stats
