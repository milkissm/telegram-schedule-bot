import re
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import xlrd

from src.utils.config import DAYS_OF_WEEK, PAIR_TIMES


class ExcelReadError(Exception):
    """Ошибка при чтении Excel-файла."""

    pass


class SheetNotFoundError(ExcelReadError):
    """В Excel-файле отсутствует лист Расписание."""

    pass


def _normalize_value(value) -> str:
    """Приводит значение ячейки к нормализованной строке."""

    if value is None:
        return ""

    if isinstance(value, float) and value.is_integer():
        value = int(value)

    value = str(value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def _read_xls(file_path: Path, sheet_name: str) -> list[list[str]]:
    """Читает старый формат Excel (.xls)."""

    book = None

    try:
        book = xlrd.open_workbook(str(file_path), formatting_info=True)

        if sheet_name not in book.sheet_names():
            raise SheetNotFoundError(f"В файле {file_path.name} отсутствует лист '{sheet_name}'")

        sheet = book.sheet_by_name(sheet_name)

        rows = [
            [sheet.cell_value(row, col) for col in range(sheet.ncols)] for row in range(sheet.nrows)
        ]

        # Разворачиваем объединённые ячейки
        for row_start, row_end, col_start, col_end in sheet.merged_cells:
            value = rows[row_start][col_start]

            for row in range(row_start, row_end):
                for col in range(col_start, col_end):
                    rows[row][col] = value

        return rows

    finally:
        if book is not None:
            book.release_resources()


def _read_xlsx(file_path: Path, sheet_name: str) -> list[list[str]]:
    """Читает современный формат Excel (.xlsx)."""

    wb = None

    try:
        wb = openpyxl.load_workbook(file_path, data_only=True)

        if sheet_name not in wb.sheetnames:
            raise SheetNotFoundError(f"В файле {file_path.name} отсутствует лист '{sheet_name}'")

        ws = wb[sheet_name]

        rows = [list(row) for row in ws.iter_rows(values_only=True)]

        # Приводим строки к одинаковой длине
        max_cols = max((len(row) for row in rows), default=0)

        for row in rows:
            row.extend([None] * (max_cols - len(row)))

        # Разворачиваем объединённые ячейки
        for merged_range in ws.merged_cells.ranges:
            min_row = merged_range.min_row - 1
            max_row = merged_range.max_row
            min_col = merged_range.min_col - 1
            max_col = merged_range.max_col

            value = rows[min_row][min_col]

            for row in range(min_row, max_row):
                for col in range(min_col, max_col):
                    rows[row][col] = value

        return rows

    finally:
        if wb is not None:
            wb.close()


def read_excel(file_path: Path, sheet_name: str = "Расписание") -> list[list[str]]:
    """
    Читает лист Расписание из Excel-файла.

    Поддерживаемые форматы: .xls и .xlsx.
    Возвращает двумерный список строк.
    """

    file_path = Path(file_path)
    extension = file_path.suffix.lower()

    try:
        if extension == ".xls":
            rows = _read_xls(file_path, sheet_name)

        elif extension == ".xlsx":
            rows = _read_xlsx(file_path, sheet_name)

        else:
            raise ExcelReadError(f"Неподдерживаемый формат файла: {extension}")

    except ExcelReadError:
        raise

    except Exception as error:
        raise ExcelReadError(f"Не удалось прочитать файл {file_path.name}: {error}") from error

    # Нормализуем значения всех ячеек
    result = [[_normalize_value(value) for value in row] for row in rows]

    # Проверяем, что таблица не пустая
    if not result or not any(value for row in result for value in row):
        raise ExcelReadError(f"Лист '{sheet_name}' в файле {file_path.name} пуст")

    return result


class StructureParseError(Exception):
    """E07. Невозможно прочитать шапку расписания."""


class GroupsRowNotFoundError(StructureParseError):
    """E09. Не найдена строка групп."""


@dataclass
class GroupColumn:
    """Индекс колонки начинается с нуля."""

    column_index: int
    name: str
    subgroup: int = 1


@dataclass
class RawLessonBlock:
    """Исходные строки занятия. Номер строки Excel начинается с единицы."""

    group: GroupColumn
    day_of_week: int | None
    pair_number: int | None
    week: int | None
    lines: list[str]
    start_row: int
    raw_day: str
    raw_time: str
    raw_week: str
    week_unspecified: bool = False


@dataclass
class ParsedStructure:
    short_name: str
    course: int
    education_form: str
    semester: str
    academic_year: str
    groups: list[GroupColumn]
    lessons: list[RawLessonBlock]
    footer_reached: bool = False


_DAY_NAMES = ("понедельник", "вторник", "среда", "четверг", "пятница", "суббота")
_FOOTERS = ("примечание:", "руководитель учебного департамента", "врио директора института")
_LABELS = {
    "институт": "short_name",
    "курс": "course",
    "форма обучения": "education_form",
    "семестр": "semester",
    "учебный год": "academic_year",
    "уч. год": "academic_year",
}
_LABEL_RE = re.compile(r"(?<!\w)(" + "|".join(map(re.escape, _LABELS)) + r")(?!\w)\s*:?\s*", re.I)
_YEAR = re.compile(r"\b\d{4}\s*[/–—-]\s*\d{4}\b")
_SUBGROUP = re.compile(r"\s*\(\s*(\d+)\s*подгруппа\s*\)\s*$", re.I)
_TIME = re.compile(r"(\d{1,2})\s*[.:]\s*(\d{2})")


def _cell(row: list[str], index: int) -> str:
    return row[index].strip() if index < len(row) else ""


def _footer(row: list[str]) -> bool:
    return any(value.strip().casefold().startswith(_FOOTERS) for value in row)


def _header(rows: list[list[str]]) -> tuple[dict[str, str], int]:
    """Читаем поля как из одной ячейки, так и из соседних ячеек."""
    fields = {}
    last = -1
    for i, row in enumerate(rows):
        # Убираем соседние повторы после разворачивания объединённых ячеек.
        cells = []
        for value in row:
            value = value.strip()
            if value and (not cells or cells[-1] != value):
                cells.append(value)
        text = " ".join(cells)
        if not text or text.casefold().startswith("группа:"):
            continue
        if _footer(row) or _TIME.match(_cell(row, 1)):
            break
        if re.search(r"\b(?:часы|время)\b", text, re.I) and "недел" in text.casefold():
            # В компактных таблицах группы могут идти сразу за заголовками.
            values = [v.strip() for v in row[3:] if v.strip()]
            if not values or any(re.match(r"[0-9]{2}[.][0-9]{2}[.][0-9]{2}", v) for v in values):
                last = i
            break
        year = _YEAR.search(text)
        if year:
            fields["academic_year"] = year.group()
            text = _YEAR.sub("", text)
            last = i
        # В заголовке встречается и обратный порядок, например «осенний семестр».
        semester = re.search(r"\b(осенний|весенний|\d{1,2})\s+семестр\b", text, re.I)
        if semester:
            fields.setdefault("semester", semester.group())
        labels = list(_LABEL_RE.finditer(text))
        if not labels and any(v.strip() for v in row[3:]) and fields:
            if "course" in fields and "short_name" in fields:
                break
        for n, match in enumerate(labels):
            last = i
            key = _LABELS[match[1].casefold()]
            end = labels[n + 1].start() if n + 1 < len(labels) else len(text)
            value = text[match.end() : end].strip(" ,;:-")

            if key == "short_name" and value:
                # Ограничиваем название института концом ячейки.
                offset = match.end()
                for cell in cells:
                    if offset < len(cell):
                        value = cell[offset:].strip(" ,;:-")[: len(value)]
                        break
                    offset -= len(cell) + 1

            if value and key != "academic_year":
                fields.setdefault(key, value)

    for label, key in _LABELS.items():
        if key != "academic_year" and not fields.get(key):
            raise StructureParseError(f"В шапке отсутствует поле «{label}»")
    course = re.match(r"\d+", fields["course"])
    if not course:
        raise StructureParseError("Не удалось определить номер курса")
    fields["course"] = course.group()
    return fields, last + 1


def _groups(rows: list[list[str]], start: int) -> tuple[list[GroupColumn], int]:
    for i in range(start, len(rows)):
        row = rows[i]
        if _footer(row) or _TIME.match(_cell(row, 1)):
            break
        if _cell(row, 0).casefold().rstrip(":") in _DAY_NAMES:
            break
        groups = []
        for j in range(3, len(row)):
            name = _cell(row, j)
            if not name or name.casefold().rstrip(":") in {"группа", "группы"}:
                continue
            match = _SUBGROUP.search(name)
            subgroup = int(match[1]) if match else 1
            if match:
                name = name[: match.start()].strip()
            if name:
                groups.append(GroupColumn(j, name, subgroup))
        if groups:
            return groups, i + 1
    raise GroupsRowNotFoundError("Не найдена строка с именами групп")


def _pair_number(raw: str) -> int | None:
    parts = re.split(r"\s*[-–—]\s*", raw.strip())
    if len(parts) > 2:
        return None
    times = []
    for part in parts:
        match = _TIME.fullmatch(part)
        if not match:
            return None
        times.append(f"{int(match[1]):02d}:{match[2]}")
    for number, (start, end) in PAIR_TIMES.items():
        if times in ([start], [start, end]):
            return number
    return None


def _slot_blocks(rows, groups, start, stop, day, time):
    """Границы слота и подблоков — полуоткрытые интервалы индексов."""
    days = {name: n for n, name in enumerate(_DAY_NAMES, 1)}
    days.update({name.casefold().rstrip("."): n for n, name in enumerate(DAYS_OF_WEEK, 1)})
    day_number = days.get(day.casefold().rstrip("."))
    pair = _pair_number(time)
    markers = []
    for i in range(start, stop):
        marker = _cell(rows[i], 2)
        if marker and (not markers or markers[-1][1] != marker):
            markers.append((i, marker))
    if not markers:
        markers.append((start, ""))
    else:
        # Не теряем содержимое перед первым маркером внутри слота.
        markers[0] = (start, markers[0][1])
    for n, (first, raw_week) in enumerate(markers):
        last = markers[n + 1][0] if n + 1 < len(markers) else stop
        weeks = (1, 2) if not raw_week else ({"1": 1, "2": 2}.get(raw_week),)
        for group in groups:
            lines = []
            for i in range(first, last):
                line = _cell(rows[i], group.column_index)
                if line:
                    lines.append(line)
            if not lines:
                continue
            # В выгрузке без маркеров могут идти две одинаковые копии занятия.
            # Сравниваем только в одной колонке, сохраняя различающиеся блоки.
            if not raw_week and len(lines) == 12 and lines[:6] == lines[6:]:
                lines = lines[:6]
            for week in weeks:
                yield RawLessonBlock(
                    group=group,
                    day_of_week=day_number,
                    pair_number=pair,
                    week=week,
                    lines=lines.copy(),
                    start_row=first + 1,
                    raw_day=day,
                    raw_time=time,
                    raw_week=raw_week,
                    week_unspecified=not raw_week,
                )


def parse_structure(rows: list[list[str]]) -> ParsedStructure:
    """Разбирает результат read_excel без записи в базу."""
    fields, after_header = _header(rows)
    groups, first = _groups(rows, after_header)
    result = ParsedStructure(
        short_name=fields["short_name"],
        course=int(fields["course"]),
        education_form=fields["education_form"],
        semester=fields["semester"],
        academic_year=fields.get("academic_year", ""),
        groups=groups,
        lessons=[],
    )
    day = time = ""
    start = None
    for i in range(first, len(rows)):
        row = rows[i]
        if _footer(row):
            result.footer_reached = True
            break
        new_day = _cell(row, 0) or day
        new_time = _cell(row, 1)
        # Повтор времени внутри объединённой ячейки продолжает текущий слот.
        if start is not None and (new_day != day or (new_time and new_time != time)):
            result.lessons.extend(_slot_blocks(rows, groups, start, i, day, time))
            start = None
        day = new_day
        if start is None and new_time:
            start, time = i, new_time
    else:
        i = len(rows)
    if start is not None:
        result.lessons.extend(_slot_blocks(rows, groups, start, i, day, time))
    return result
