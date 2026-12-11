"""Workspace-scoped file operations; paths cannot escape the assistant workspace."""
import logging
import os
import stat
from pathlib import Path

logger = logging.getLogger(__name__)


class FileManager:
    def __init__(self, workspace="workspace", max_read_bytes=1024 * 1024):
        if isinstance(max_read_bytes, bool) or not isinstance(max_read_bytes, int) or max_read_bytes < 1:
            raise ValueError("Лимит чтения должен быть положительным целым числом.")
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.max_read_bytes = max_read_bytes

    def _resolve_path(self, filepath):
        if not isinstance(filepath, str) or not filepath.strip():
            raise ValueError("Укажите путь к файлу.")
        candidate = Path(filepath).expanduser()
        if not candidate.is_absolute():
            candidate = self.workspace / candidate
        resolved = candidate.resolve(strict=False)
        try:
            common = os.path.commonpath((str(self.workspace), str(resolved)))
        except ValueError as exc:
            raise ValueError("Недопустимый путь к файлу.") from exc
        if common != str(self.workspace):
            raise ValueError("Доступ разрешён только к файлам внутри папки workspace.")
        return resolved

    async def create_file(self, filepath):
        try:
            path = self._resolve_path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8"):
                pass
            return f"Файл создан в рабочей папке: {path.relative_to(self.workspace)}"
        except FileExistsError:
            return "Файл уже существует; существующее содержимое не изменено."
        except (OSError, ValueError) as exc:
            logger.warning("Не удалось создать файл: %s", exc)
            return f"Ошибка при создании файла: {exc}"

    async def read_file(self, filepath):
        try:
            path = self._resolve_path(filepath)
            if path.is_dir():
                return "Указанный путь не является обычным файлом."
            # Open the final path component without following symlinks where
            # the platform supports O_NOFOLLOW, then validate the opened inode.
            # This also avoids a stat/open size-check race on the file itself.
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            descriptor = os.open(path, flags)
            with os.fdopen(descriptor, "rb") as stream:
                metadata = os.fstat(stream.fileno())
                if not stat.S_ISREG(metadata.st_mode):
                    return "Указанный путь не является обычным файлом."
                if metadata.st_size > self.max_read_bytes:
                    return f"Файл слишком большой для чтения (лимит {self.max_read_bytes} байт)."
                raw = stream.read(self.max_read_bytes + 1)
            if len(raw) > self.max_read_bytes:
                return f"Файл слишком большой для чтения (лимит {self.max_read_bytes} байт)."
            content = raw.decode("utf-8")
            return f"Содержание файла:\n{content}"
        except FileNotFoundError:
            return "Файл не найден в рабочей папке."
        except IsADirectoryError:
            return "Указанный путь не является обычным файлом."
        except (OSError, UnicodeError, ValueError) as exc:
            logger.warning("Не удалось прочитать файл: %s", exc)
            return f"Ошибка при чтении файла: {exc}"

    async def delete_file(self, filepath):
        try:
            path = self._resolve_path(filepath)
            if not path.is_file():
                return "Удалять разрешено только обычные файлы внутри workspace."
            path.unlink()
            return f"Файл удалён из рабочей папки: {path.relative_to(self.workspace)}"
        except FileNotFoundError:
            return "Файл не найден в рабочей папке."
        except (OSError, ValueError) as exc:
            logger.warning("Не удалось удалить файл: %s", exc)
            return f"Ошибка при удалении файла: {exc}"
