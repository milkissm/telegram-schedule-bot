"""Генерация тестового расписания и текущей учебной недели.

Запуск из корня проекта:

    python -m scripts.seed_schedule

Скрипт берёт группы из справочника, сгенерированных данных и заполняет
schedule для недель 1-2, дней 1-6 и пар 1-6. Генерация детерминированная:
используется отдельный генератор random.Random(42), а не глобальный random.
Группы, у которых расписание уже есть, пропускаются.

Флаг --reset удаляет всё расписание и строку settings (напоминания удаляются
каскадом). Он допустим только на тестовой базе.
"""

import argparse
import asyncio
import random
import sys
from datetime import date, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import InterfaceError, OperationalError

from src.database.connection import async_session_factory
from src.database.models import Group, Schedule, Settings

SEED = 42
WEEKS = (1, 2)
DAYS = range(1, 7)
PAIRS = range(1, 7)
LESSONS_PER_DAY = (2, 3)

SUBJECTS = (
    "Математический анализ",
    "Линейная алгебра",
    "Теория вероятностей",
    "Программирование",
    "Базы данных",
    "Операционные системы",
    "Компьютерные сети",
    "Системный анализ",
)
TEACHERS = (
    "Иванов И. И.",
    "Петрова А. С.",
    "Сидоров В. Н.",
    "Кузнецова Е. М.",
    "Смирнов Д. А.",
    "Волков П. Р.",
)
ROOMS = ("101", "202", "305", "401", "512", "А-14", "Б-21")
BUILDINGS = ("Корпус 1", "Корпус 2", "Корпус 3")
LESSON_TYPES = ("лекция", "пр. занятие", "лаб. работа", "практика")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Разбирает аргументы командной строки."""

    parser = argparse.ArgumentParser(
        description="Генерирует тестовое расписание для групп из справочника."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="удалить schedule и settings перед генерацией (только тестовая БД)",
    )
    return parser.parse_args(argv)


def current_monday(today: date | None = None) -> date:
    """Возвращает понедельник недели, в которую попадает today."""

    today = today or date.today()
    return today - timedelta(days=today.weekday())


def generate_lessons(group_id: int, rng: random.Random) -> list[Schedule]:
    """Генерирует занятия одной группы за две недели."""

    lessons: list[Schedule] = []
    for week in WEEKS:
        for day_of_week in DAYS:
            lessons_count = rng.randint(*LESSONS_PER_DAY)
            pair_numbers = sorted(rng.sample(list(PAIRS), lessons_count))
            for pair_number in pair_numbers:
                lessons.append(
                    Schedule(
                        group_id=group_id,
                        week=week,
                        day_of_week=day_of_week,
                        pair_number=pair_number,
                        subject=rng.choice(SUBJECTS),
                        teacher=rng.choice(TEACHERS),
                        room=rng.choice(ROOMS),
                        building=rng.choice(BUILDINGS),
                        lesson_type=rng.choice(LESSON_TYPES),
                    )
                )
    return lessons


async def seed_schedule(reset: bool) -> dict[str, int | date | str]:
    """Генерирует расписание, обновляет settings и возвращает счётчики."""

    async with async_session_factory() as session:
        groups = list((await session.scalars(select(Group).order_by(Group.id))).all())
        if not groups:
            raise LookupError("Справочник групп пуст. Сначала выполните 03.12.")

        deleted_lessons = 0
        if reset:
            result = await session.execute(delete(Schedule))
            deleted_lessons = result.rowcount or 0
            await session.execute(delete(Settings))

        existing_group_ids = set(
            (await session.scalars(select(Schedule.group_id).distinct())).all()
        )

        rng = random.Random(SEED)
        lessons_created = 0
        groups_processed = 0

        for group in groups:
            if group.id in existing_group_ids:
                continue
            lessons = generate_lessons(group.id, rng)
            session.add_all(lessons)
            lessons_created += len(lessons)
            groups_processed += 1

        week_start_date = current_monday()
        settings = await session.get(Settings, 1)
        if settings is None:
            settings = Settings(
                id=1,
                week_number=1,
                week_start_date=week_start_date,
            )
            session.add(settings)
            settings_action = "создана"
        else:
            settings.week_number = 1
            settings.week_start_date = week_start_date
            settings_action = "обновлена"

        await session.commit()

    return {
        "groups_total": len(groups),
        "groups_processed": groups_processed,
        "groups_skipped": len(existing_group_ids),
        "lessons_created": lessons_created,
        "deleted_lessons": deleted_lessons,
        "week_start_date": week_start_date,
        "settings_action": settings_action,
    }


def print_stats(stats: dict[str, int | date | str], reset: bool) -> None:
    """Печатает результат генерации."""

    if reset:
        print(f"Удалено занятий: {stats['deleted_lessons']}")
    print(f"Групп в справочнике (строки подгрупп): {stats['groups_total']}")
    print(f"Пропущено групп с готовым расписанием: {stats['groups_skipped']}")
    print(f"Обработано групп: {stats['groups_processed']}")
    print(f"Создано занятий: {stats['lessons_created']}")
    print(
        "settings: "
        f"id=1, week_number=1, week_start_date={stats['week_start_date']} "
        f"({stats['settings_action']})"
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.reset:
        print(
            "ВНИМАНИЕ: --reset удаляет всё расписание и строку settings, "
            "напоминания удалятся каскадом."
        )
        print("Флаг допустим только на тестовой базе.")

    try:
        stats = asyncio.run(seed_schedule(reset=args.reset))
    except LookupError as error:
        print(error)
        print("Запустите: python -m scripts.seed_catalogs")
        return 1
    except (OperationalError, InterfaceError, OSError) as error:
        print("Не удалось подключиться к базе и сгенерировать расписание.")
        print("Проверьте, что PostgreSQL запущен, а DATABASE_URL в .env верен.")
        print(f"Причина: {error}")
        return 1

    print_stats(stats, reset=args.reset)
    return 0


if __name__ == "__main__":
    sys.exit(main())
