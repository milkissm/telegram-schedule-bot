import shutil
import zipfile
from pathlib import Path

import pytest

from src.parsers import zip_handler
from src.parsers.zip_handler import (
    ArchiveUnpackError,
    cleanup_temp_dir,
    extract_zip,
)


def create_zip(path: Path, files: dict[str, bytes]) -> None:
    """Создаёт тестовый ZIP-архив."""
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)


def test_extract_valid_zip(tmp_path):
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


def test_extract_non_zip_file(tmp_path):
    """Проверяет обработку файла, который не является ZIP-архивом."""
    archive_path = tmp_path / "not_archive.zip"
    archive_path.write_text("Это обычный текстовый файл", encoding="utf-8")

    with pytest.raises(ArchiveUnpackError):
        extract_zip(archive_path)


def test_extract_zip_slip(tmp_path, monkeypatch):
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


def test_cleanup_after_unpack_error(tmp_path, monkeypatch):
    """Проверяет удаление временной папки после ошибки распаковки."""
    archive_path = tmp_path / "empty.zip"
    temp_dir = tmp_path / "temporary"

    create_zip(archive_path, {"readme.txt": b"unsupported file"})

    monkeypatch.setattr(
        zip_handler.tempfile,
        "mkdtemp",
        lambda prefix: str(temp_dir),
    )

    with pytest.raises(ArchiveUnpackError):
        extract_zip(archive_path)

    assert not temp_dir.exists()


def test_cleanup_temp_dir(tmp_path):
    """Проверяет удаление временной папки с файлами."""

    temp_dir = tmp_path / "temporary"
    temp_dir.mkdir()

    file_path = temp_dir / "schedule.xlsx"
    file_path.write_text("test", encoding="utf-8")

    cleanup_temp_dir(temp_dir)

    assert not temp_dir.exists()


def test_cleanup_temp_dir_repeat_call(tmp_path):
    """Проверяет повторный вызов очистки."""

    temp_dir = tmp_path / "temporary"
    temp_dir.mkdir()

    cleanup_temp_dir(temp_dir)
    cleanup_temp_dir(temp_dir)

    assert not temp_dir.exists()


def test_cleanup_temp_dir_readonly_file(tmp_path):
    """Проверяет удаление папки с файлом только для чтения."""

    temp_dir = tmp_path / "temporary"
    temp_dir.mkdir()

    file_path = temp_dir / "readonly.txt"
    file_path.write_text("test", encoding="utf-8")
    file_path.chmod(0o444)

    cleanup_temp_dir(temp_dir)

    assert not temp_dir.exists()

def test_cleanup_temp_dir_nested_dirs(tmp_path):
    """Проверяет удаление временной папки с вложенными каталогами."""

    temp_dir = tmp_path / "temporary"
    nested_dir = temp_dir / "folder" / "nested"
    nested_dir.mkdir(parents=True)

    file_path = nested_dir / "schedule.xlsx"
    file_path.write_text("test", encoding="utf-8")

    cleanup_temp_dir(temp_dir)

    assert not temp_dir.exists()
