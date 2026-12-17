"""Заполнение справочников институтов, курсов и групп тестовыми данными.

Запуск из корня проекта:

    python -m scripts.seed_catalogs

Скрипт читает data/sample_groups.json и создаёт недостающие записи в
institutes, courses и groups. Повторный запуск дублей не создаёт: каждая
запись ищется по своему естественному ключу. Остальные таблицы скрипт
не трогает.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import InterfaceError, OperationalError

from src.database.connection import async_session_factory, engine
from src.database.models import Course, Group, Institute

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = PROJECT_ROOT / "data" / "sample_groups.json"

# В фикстуре нет уровня образования: все 27 групп ИКИТ относятся к бакалавриату
# (docs/database_schema.md, §6.5).
DEGREE_LEVEL = "bachelor"


def load_fixture() -> dict[str, Any]:
    """Читает фикстуру по пути от корня проекта."""

    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


async def seed_catalogs() -> dict[str, dict[str, int]]:
    """Создаёт недостающие институты, курсы и группы. Возвращает счётчики."""

    data = load_fixture()
    stats = {
        "institutes": {"created": 0, "existing": 0},
        "courses": {"created": 0, "existing": 0},
        "groups": {"created": 0, "existing": 0},
    }

    async with async_session_factory() as session:
        for institute_data in data["institutes"]:
            institute = await session.scalar(
                select(Institute).where(Institute.short_name == institute_data["short_name"])
            )
            if institute is None:
                institute = Institute(
                    name=institute_data["name"],
                    short_name=institute_data["short_name"],
                )
                session.add(institute)
                await session.flush()
                stats["institutes"]["created"] += 1
            else:
                stats["institutes"]["existing"] += 1

            for course_data in institute_data["courses"]:
                course = await session.scalar(
                    select(Course).where(
                        Course.institute_id == institute.id,
                        Course.degree_level == DEGREE_LEVEL,
                        Course.course_number == course_data["course_number"],
                    )
                )
                if course is None:
                    course = Course(
                        institute_id=institute.id,
                        degree_level=DEGREE_LEVEL,
                        course_number=course_data["course_number"],
                    )
                    session.add(course)
                    await session.flush()
                    stats["courses"]["created"] += 1
                else:
                    stats["courses"]["existing"] += 1

                for group_data in course_data["groups"]:
                    for subgroup in group_data["subgroups"]:
                        group = await session.scalar(
                            select(Group).where(
                                Group.course_id == course.id,
                                Group.name == group_data["name"],
                                Group.subgroup == subgroup,
                            )
                        )
                        if group is None:
                            group = Group(
                                course_id=course.id,
                                name=group_data["name"],
                                subgroup=subgroup,
                            )
                            session.add(group)
                            stats["groups"]["created"] += 1
                        else:
                            stats["groups"]["existing"] += 1

        await session.commit()

    await engine.dispose()
    return stats


def print_stats(stats: dict[str, dict[str, int]]) -> None:
    """Печатает счётчики созданных и уже существовавших записей."""

    labels = (
        ("institutes", "Институты"),
        ("courses", "Курсы"),
        ("groups", "Группы (строки подгрупп)"),
    )
    total_created = 0
    total_existing = 0
    for key, label in labels:
        created = stats[key]["created"]
        existing = stats[key]["existing"]
        total_created += created
        total_existing += existing
        print(f"{label}: создано {created}, уже было {existing}")
    print(f"Итого: создано {total_created}, уже было {total_existing}")


def main() -> int:
    if not FIXTURE_PATH.is_file():
        print(f"Не найден файл фикстуры: {FIXTURE_PATH}")
        return 1

    try:
        stats = asyncio.run(seed_catalogs())
    except (OperationalError, InterfaceError, OSError) as error:
        print("Не удалось подключиться к базе и заполнить справочники.")
        print("Проверьте, что PostgreSQL запущен, а DATABASE_URL в .env верен.")
        print(f"Причина: {error}")
        return 1

    print(f"Фикстура: {FIXTURE_PATH.relative_to(PROJECT_ROOT).as_posix()}")
    print_stats(stats)
    return 0


if __name__ == "__main__":
    sys.exit(main())
