import re
from pathlib import Path

import xlrd
import openpyxl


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
