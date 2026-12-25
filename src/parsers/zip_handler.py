import shutil
import stat
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath

from src.utils.config import (
    ALLOWED_EXTENSIONS,
    MAX_ARCHIVE_FILES,
    MAX_ARCHIVE_SIZE_MB,
    MAX_UNPACKED_SIZE_MB,
)


class ArchiveUnpackError(Exception):
    """Ошибка проверки или распаковки ZIP-архива."""


@dataclass
class ArchiveScan:
    """Результат классификации файлов распакованного архива."""

    excel_files: list[Path]
    other_files: list[Path]
    nested_files: list[Path]


def collect_excel_files(temp_dir: Path) -> ArchiveScan:
    """Отбирает Excel-файлы из корня и классифицирует остальные файлы."""

    temp_dir = Path(temp_dir)

    excel_files = []
    other_files = []
    nested_files = []

    for file_path in sorted(temp_dir.rglob("*")):
        if not file_path.is_file():
            continue

        relative_path = file_path.relative_to(temp_dir)

        # Игнорируем служебные файлы macOS и Windows.
        if (
            "__MACOSX" in relative_path.parts
            or file_path.name in {".DS_Store", "Thumbs.db"}
        ):
            continue

        # Проверяем расширение без учёта регистра.
        if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
            if len(relative_path.parts) == 1:
                other_files.append(file_path)
            continue

        # Excel-файлы из вложенных папок не обрабатываем.
        if len(relative_path.parts) > 1:
            nested_files.append(file_path)
        else:
            excel_files.append(file_path)

    return ArchiveScan(
        excel_files=excel_files,
        other_files=other_files,
        nested_files=nested_files,
    )


def extract_zip(archive_path: Path) -> Path:
    """Безопасно распаковывает ZIP-архив во временную папку."""

    archive_path = Path(archive_path)
    temp_dir = None

    # Проверяем существование архива.
    if not archive_path.exists() or not archive_path.is_file():
        raise ArchiveUnpackError(
            f"Файл архива не найден: {archive_path}"
        )

    # Проверяем размер сжатого архива.
    if archive_path.stat().st_size > MAX_ARCHIVE_SIZE_MB * 1024 * 1024:
        raise ArchiveUnpackError(
            f"Размер архива превышает {MAX_ARCHIVE_SIZE_MB} МБ."
        )

    # Проверяем, что файл является ZIP-архивом.
    if not zipfile.is_zipfile(archive_path):
        raise ArchiveUnpackError("Файл не является корректным ZIP-архивом.")

    try:
        # Создаём временную папку.
        temp_dir = Path(tempfile.mkdtemp(prefix="sfu_schedule_"))
        root = temp_dir.resolve()

        with zipfile.ZipFile(archive_path, "r") as archive:
            entries = []

            # Проверяем содержимое архива.
            for info in archive.infolist():
                filename = info.filename

                if not filename:
                    raise ArchiveUnpackError(
                        "В архиве обнаружен файл без имени."
                    )

                # Проверяем путь даже у записей каталогов.
                normalized_name = filename.replace("\\", "/")
                zip_path = PurePosixPath(normalized_name)
                windows_path = PureWindowsPath(filename)

                if (
                    zip_path.is_absolute()
                    or windows_path.is_absolute()
                    or windows_path.drive
                    or ".." in zip_path.parts
                    or "\x00" in filename
                ):
                    raise ArchiveUnpackError(
                        f"Недопустимый путь в архиве: {filename}"
                    )

                # Каталоги не считаем файлами.
                if info.is_dir():
                    continue

                # Игнорируем служебные файлы.
                if (
                    "__MACOSX" in zip_path.parts
                    or zip_path.name in {".DS_Store", "Thumbs.db"}
                ):
                    continue

                # Запрещаем символические ссылки и специальные файлы.
                file_type = stat.S_IFMT(info.external_attr >> 16)

                if file_type not in (0, stat.S_IFREG):
                    raise ArchiveUnpackError(
                        f"Недопустимый тип файла: {filename}"
                    )

                # Запрещаем файлы, защищённые паролем.
                if info.flag_bits & 0x1:
                    raise ArchiveUnpackError(
                        f"Файл защищён паролем: {filename}"
                    )

                entries.append((info, zip_path))

            # Проверяем количество файлов.
            if len(entries) > MAX_ARCHIVE_FILES:
                raise ArchiveUnpackError(
                    f"В архиве больше {MAX_ARCHIVE_FILES} файлов."
                )

            # Проверяем суммарный распакованный размер.
            total_size = sum(info.file_size for info, _ in entries)

            if total_size > MAX_UNPACKED_SIZE_MB * 1024 * 1024:
                raise ArchiveUnpackError(
                    f"Распакованный размер превышает "
                    f"{MAX_UNPACKED_SIZE_MB} МБ."
                )

            for info, zip_path in entries:
                # Вложенные ZIP-архивы запрещены.
                if zip_path.suffix.lower() == ".zip":
                    raise ArchiveUnpackError(
                        f"Вложенные ZIP-архивы запрещены: {info.filename}"
                    )

                # Формируем путь назначения.
                destination = root.joinpath(*zip_path.parts)
                resolved_destination = destination.resolve()

                # Дополнительная защита от выхода за пределы папки.
                try:
                    resolved_destination.relative_to(root)
                except ValueError as error:
                    raise ArchiveUnpackError(
                        f"Попытка выхода за пределы временной папки: "
                        f"{info.filename}"
                    ) from error

                # Создаём необходимые вложенные папки.
                destination.parent.mkdir(parents=True, exist_ok=True)

                # Распаковываем файл без extractall().
                with archive.open(info, "r") as source:
                    with destination.open("wb") as target:
                        shutil.copyfileobj(source, target)

        return temp_dir

    except ArchiveUnpackError:
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)
        raise

    except (
        zipfile.BadZipFile,
        RuntimeError,
        OSError,
        EOFError,
        NotImplementedError,
        ValueError,
    ) as error:
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)

        raise ArchiveUnpackError(
            f"Не удалось распаковать ZIP-архив: {error}"
        ) from error
