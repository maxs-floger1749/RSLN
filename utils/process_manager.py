"""Safe process launching and termination without shell interpolation."""
import logging
import os
import re
import shlex
import subprocess

logger = logging.getLogger(__name__)
_PROCESS_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")


class ProcessManager:
    async def start_process(self, process_name):
        try:
            if not isinstance(process_name, str) or not process_name.strip():
                return "Укажите имя программы."
            arguments = shlex.split(process_name, posix=(os.name != "nt"))
            if not arguments or any("\x00" in item for item in arguments):
                return "Некорректная команда запуска."
            subprocess.Popen(arguments, shell=False, close_fds=(os.name != "nt"))
            return f"Процесс '{arguments[0]}' запущен"
        except FileNotFoundError:
            logger.warning("Программа не найдена: %s", process_name)
            return f"Программа не найдена: {process_name}"
        except (ValueError, OSError) as exc:
            logger.exception("Не удалось запустить процесс.")
            return f"Ошибка при запуске процесса: {exc}"

    async def terminate_process(self, process_name):
        if not isinstance(process_name, str) or not _PROCESS_NAME.fullmatch(process_name):
            return "Некорректное имя процесса. Разрешены буквы, цифры, точка, дефис и подчёркивание."
        try:
            if os.name == "nt":
                result = subprocess.run(
                    ["taskkill", "/IM", process_name, "/F"],
                    capture_output=True, text=True, timeout=10, check=False,
                )
            elif os.name == "posix":
                result = subprocess.run(
                    ["pkill", "-x", process_name],
                    capture_output=True, text=True, timeout=10, check=False,
                )
            else:
                return "Завершение процессов не поддерживается на этой платформе."
            if result.returncode == 0:
                return f"Процесс '{process_name}' завершён."
            if result.returncode == 1:
                return f"Процесс '{process_name}' не найден."
            logger.warning("Команда завершения процесса завершилась с кодом %s", result.returncode)
            return "Не удалось завершить процесс. Проверьте права доступа."
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.exception("Ошибка при завершении процесса.")
            return f"Ошибка при завершении процесса: {exc}"
