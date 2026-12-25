"""Общие утилиты форматирования."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.utils.config import MAX_MESSAGE_LENGTH

if TYPE_CHECKING:
    from src.services.schedule_service import ImportReport


def _plural_ru(count: int, one: str, few: str, many: str) -> str:
    """Выбирает форму существительного для числа count."""

    if count % 10 == 1 and count % 100 != 11:
        return one
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return few
    return many


def _clean_message(message: Any) -> str:
    """Приводит сообщение к одной строке без лишних пробелов."""

    return " ".join(str(message).split())


def _format_issue_line(
    file_name: str | None,
    code: str,
    message: str,
    row: int | None = None,
    count: int | None = None,
) -> str:
    """Форматирует одну строку ошибки или предупреждения."""

    prefix = f"{file_name}: " if file_name else ""
    line = f"• {prefix}{code}: {message}" if code else f"• {prefix}{message}"

    if row is not None:
        line += f", строка {row}"

    if count is not None:
        line += f" ({count} {_plural_ru(count, 'случай', 'случая', 'случаев')})"

    return line


def _format_errors(errors: list[Any]) -> list[str]:
    """Форматирует ошибки без группировки."""

    lines: list[str] = []
    for issue in errors:
        lines.append(
            _format_issue_line(
                file_name=getattr(issue, "file_name", None),
                code=str(getattr(issue, "code", "")),
                message=_clean_message(getattr(issue, "message", "")),
                row=getattr(issue, "row", None),
            )
        )
    return lines


def _group_warnings(warnings: list[Any]) -> list[tuple[str, int]]:
    """Группирует одинаковые предупреждения и считает повторы."""

    grouped: dict[tuple[str | None, str, str], int] = {}

    for issue in warnings:
        file_name = getattr(issue, "file_name", None)
        code = str(getattr(issue, "code", ""))
        message = _clean_message(getattr(issue, "message", ""))
        count = int(getattr(issue, "count", 1) or 1)
        key = (file_name, code, message)
        grouped[key] = grouped.get(key, 0) + count

    lines: list[tuple[str, int]] = []
    for (file_name, code, message), count in grouped.items():
        lines.append(
            (
                _format_issue_line(
                    file_name=file_name,
                    code=code,
                    message=message,
                    count=count,
                ),
                count,
            )
        )
    return lines


def _build_report(
    header: str,
    error_lines: list[str],
    warning_lines: list[str],
    omitted_errors: int = 0,
    omitted_warnings: int = 0,
) -> str:
    """Собирает итоговый текст отчёта из готовых блоков."""

    blocks = [header]

    if error_lines or omitted_errors:
        lines = ["Ошибки:", *error_lines]
        if omitted_errors:
            plural = _plural_ru(omitted_errors, "ошибка", "ошибки", "ошибок")
            lines.append(f"... и ещё {omitted_errors} {plural}")
        blocks.append("\n".join(lines))

    if warning_lines or omitted_warnings:
        lines = ["Предупреждения:", *warning_lines]
        if omitted_warnings:
            plural = _plural_ru(
                omitted_warnings,
                "предупреждение",
                "предупреждения",
                "предупреждений",
            )
            lines.append(f"... и ещё {omitted_warnings} {plural}")
        blocks.append("\n".join(lines))

    return "\n\n".join(blocks)


def format_import_report(report: ImportReport) -> str:
    """Форматирует отчёт о загрузке архива для администратора."""

    header = "\n".join(
        [
            "Загрузка завершена.",
            "",
            f"Файлов в архиве: {report.files_total}",
            f"Разобрано: {report.files_parsed}",
            f"Ошибок: {len(report.errors)}",
            "",
            f"Загружено пар: {report.lessons_loaded}",
            f"Обновлено групп: {report.groups_updated}",
            f"Новых групп: {report.new_groups}",
        ]
    )

    error_lines = _format_errors(list(report.errors))
    warning_entries = _group_warnings(list(report.warnings))
    warning_lines = [line for line, _ in warning_entries]
    total_warnings = sum(count for _, count in warning_entries)

    full = _build_report(header, error_lines, warning_lines)
    if len(full) <= MAX_MESSAGE_LENGTH:
        return full

    if warning_entries:
        for visible_count in range(len(warning_entries) - 1, -1, -1):
            visible_warning_lines = warning_lines[:visible_count]
            omitted_warnings = total_warnings - sum(
                count for _, count in warning_entries[:visible_count]
            )
            text = _build_report(
                header,
                error_lines,
                visible_warning_lines,
                omitted_warnings=omitted_warnings,
            )
            if len(text) <= MAX_MESSAGE_LENGTH:
                return text

    errors_only = _build_report(header, error_lines, [])
    if len(errors_only) <= MAX_MESSAGE_LENGTH:
        return errors_only

    for visible_count in range(len(error_lines) - 1, -1, -1):
        text = _build_report(
            header,
            error_lines[:visible_count],
            [],
            omitted_errors=len(error_lines) - visible_count,
        )
        if len(text) <= MAX_MESSAGE_LENGTH:
            return text

    fallback = _build_report(
        header,
        [],
        [],
        omitted_errors=len(error_lines),
    )
    return fallback[:MAX_MESSAGE_LENGTH]
