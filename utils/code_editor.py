"""Create user-authored Python files inside the assistant workspace."""
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class CodeEditor:
    def __init__(self, workspace="workspace"):
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)

    def create_code(self, filename, code):
        try:
            if not isinstance(filename, str) or not isinstance(code, str):
                return "Имя файла и исходный код должны быть текстом."
            name = Path(filename).name
            if name != filename or name in ("", ".", ".."):
                return "Разрешено указывать только имя файла без пути."
            if not name.endswith(".py"):
                name += ".py"
            if len(name) > 120 or "\x00" in name:
                return "Некорректное имя файла."
            path = (self.workspace / name).resolve()
            if path.parent != self.workspace:
                return "Файл должен находиться в рабочей папке."
            with path.open("x", encoding="utf-8") as stream:
                stream.write(code)
            logger.info("Создан файл кода в workspace: %s", name)
            return f"Файл кода создан в workspace: {name}"
        except FileExistsError:
            return "Файл уже существует; он не был перезаписан."
        except OSError as exc:
            logger.exception("Не удалось создать файл кода.")
            return f"Ошибка при создании файла кода: {exc}"
