
import shutil
import zipfile
from pathlib import Path

import pytest

from src.parsers import zip_handler
from src.parsers.zip_handler import (
    ArchiveScan,
    ArchiveUnpackError,
    collect_excel_files,
    extract_zip,
)


def create_zip(path: Path, files: dict[str, bytes]) -> None:
    """Создаёт тестовый ZIP-архив."""
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)


def test_extract_valid_zip(tmp_path: Path) -> None:
    """Проверяет распаковку архива с двумя Excel-файлами."""
    archive_path = tmp_path / "schedule.zip"

    create_zip(
        archive_path,
        {
            "schedule.xls": b"excel file 1",
            "folder/schedule.xlsx": b"excel file 2",
        },
    )

    result = extract_zip(archive_path)

    try:
        assert result.exists()
        assert (result / "schedule.xls").read_bytes() == b"excel file 1"
        assert (
            result / "folder" / "schedule.xlsx"
        ).read_bytes() == b"excel file 2"
    finally:
        shutil.rmtree(result, ignore_errors=True)


def test_extract_non_zip_file(tmp_path: Path) -> None:
    """Проверяет обработку файла, который не является ZIP-архивом."""
    archive_path = tmp_path / "not_archive.zip"
    archive_path.write_text("Это обычный текстовый файл", encoding="utf-8")

    with pytest.raises(ArchiveUnpackError):
        extract_zip(archive_path)


def test_extract_zip_slip(tmp_path: Path, monkeypatch) -> None:
    """Проверяет защиту от выхода за пределы временной папки."""
    archive_path = tmp_path / "dangerous.zip"
    temp_dir = tmp_path / "temporary"

    create_zip(
        archive_path,
        {
            "schedule.xlsx": b"excel file",
            "../../server.py": b"dangerous content",
        },
    )

    monkeypatch.setattr(
        zip_handler.tempfile,
        "mkdtemp",
        lambda prefix: str(temp_dir),
    )

    with pytest.raises(ArchiveUnpackError):
        extract_zip(archive_path)

    assert not temp_dir.exists()


def test_cleanup_after_unpack_error(tmp_path: Path, monkeypatch) -> None:
    """Проверяет удаление временной папки после ошибки распаковки."""
    archive_path = tmp_path / "schedule.zip"
    temp_dir = tmp_path / "temporary"

    create_zip(archive_path, {"schedule.xlsx": b"excel file"})

    monkeypatch.setattr(
        zip_handler.tempfile,
        "mkdtemp",
        lambda prefix: str(temp_dir),
    )

    def fail_copy(*args) -> None:
        raise OSError("Ошибка копирования")

    monkeypatch.setattr(zip_handler.shutil, "copyfileobj", fail_copy)

    with pytest.raises(ArchiveUnpackError):
        extract_zip(archive_path)

    assert not temp_dir.exists()


def test_collect_excel_files_from_archive(tmp_path: Path) -> None:
    """Проверяет классификацию файлов архива."""

    (tmp_path / "schedule.xls").write_bytes(b"test")
    (tmp_path / "report.xlsx").write_bytes(b"test")
    (tmp_path / "readme.txt").write_text("test")
    (tmp_path / "macro.xlsm").write_bytes(b"test")
    (tmp_path / "UPPER.XLSX").write_bytes(b"test")
    (tmp_path / ".DS_Store").write_bytes(b"")
    (tmp_path / "Thumbs.db").write_bytes(b"")

    nested_dir = tmp_path / "folder"
    nested_dir.mkdir()
    (nested_dir / "nested.xlsx").write_bytes(b"test")
    (nested_dir / "notes.txt").write_text("test")

    mac_dir = tmp_path / "__MACOSX"
    mac_dir.mkdir()
    (mac_dir / "._schedule.xlsx").write_bytes(b"test")

    result = collect_excel_files(tmp_path)

    assert isinstance(result, ArchiveScan)
    assert [path.name for path in result.excel_files] == [
        "report.xlsx",
        "schedule.xls",
        "UPPER.XLSX",
    ]
    assert [path.name for path in result.other_files] == [
        "macro.xlsm",
        "readme.txt",
    ]
    assert [path.name for path in result.nested_files] == [
        "nested.xlsx",
    ]

    assert tmp_path.exists()


def test_collect_excel_files_empty_directory(tmp_path: Path) -> None:
    """Проверяет обработку пустой папки."""

    result = collect_excel_files(tmp_path)

    assert result.excel_files == []
    assert result.other_files == []
    assert result.nested_files == []

def test_extract_and_collect_excel_files(tmp_path: Path) -> None:
    """Проверяет распаковку архива и классификацию всех файлов."""

    archive_path = tmp_path / "mixed.zip"

    create_zip(
        archive_path,
        {
            "schedule.xls": b"excel",
            "report.xlsx": b"excel",
            "readme.txt": b"text",
            "macro.xlsm": b"macro",
            "folder/nested.xlsx": b"nested excel",
            ".DS_Store": b"",
            "Thumbs.db": b"",
            "__MACOSX/._schedule.xlsx": b"",
        },
    )

    extracted_dir = extract_zip(archive_path)

    try:
        result = collect_excel_files(extracted_dir)

        assert [path.name for path in result.excel_files] == [
            "report.xlsx",
            "schedule.xls",
        ]
        assert [path.name for path in result.other_files] == [
            "macro.xlsm",
            "readme.txt",
        ]
        assert [path.name for path in result.nested_files] == [
            "nested.xlsx",
        ]
    finally:
        shutil.rmtree(extracted_dir, ignore_errors=True)