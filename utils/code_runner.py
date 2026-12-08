"""Run explicitly requested Python scripts from workspace with a hard timeout.

This is not a security sandbox: scripts still run with the current user's OS permissions.
Only run code you wrote or have reviewed.
"""
import logging
import os
import subprocess
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


class CodeRunner:
    def __init__(self, workspace="workspace", timeout_seconds=10, max_script_bytes=512 * 1024):
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.timeout_seconds = timeout_seconds
        self.max_script_bytes = max_script_bytes

    def run_code(self, filepath):
        try:
            if not isinstance(filepath, str) or not filepath.strip():
                return "Укажите имя Python-файла."
            candidate = Path(filepath)
            if not candidate.is_absolute():
                candidate = self.workspace / candidate
            path = candidate.resolve(strict=True)
            if os.path.commonpath((str(self.workspace), str(path))) != str(self.workspace):
                return "Запуск разрешён только для файлов внутри workspace."
            if path.suffix.lower() != ".py" or not path.is_file():
                return "Указан неверный формат или файл не найден. Требуется существующий .py файл."
            if path.stat().st_size > self.max_script_bytes:
                return "Файл слишком большой для запуска."
            result = subprocess.run(
                [sys.executable, str(path)],
                cwd=str(self.workspace),
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout_seconds,
                check=False,
            )
            stdout = result.stdout[:20000]
            stderr = result.stderr[:20000]
            if result.returncode == 0:
                return "Код выполнен (не в песочнице).\n" + stdout
            return f"Скрипт завершился с кодом {result.returncode}.\n{stderr or stdout}"
        except FileNotFoundError:
            return "Файл не найден в рабочей папке."
        except subprocess.TimeoutExpired:
            return f"Время выполнения превышено ({self.timeout_seconds} с)."
        except (OSError, ValueError) as exc:
            logger.exception("Ошибка при запуске Python-файла.")
            return f"Ошибка при выполнении кода: {exc}"
