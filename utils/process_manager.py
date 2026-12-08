"""Track and stop only processes launched by this manager."""
import asyncio
import logging
import ntpath
import os
import shlex
import subprocess

logger = logging.getLogger(__name__)


class ProcessManager:
    """Launch processes without a shell and retain handles for safe termination."""

    def __init__(self):
        self._processes = {}

    @staticmethod
    def _executable_name(command):
        return ntpath.basename(os.path.basename(command)).casefold()

    async def start_process(self, process_name):
        if not isinstance(process_name, str) or not process_name.strip():
            return "Укажите имя программы."
        if len(process_name) > 4096:
            return "Команда запуска слишком длинная."
        try:
            arguments = shlex.split(process_name, posix=(os.name != "nt"))
            if not arguments or any("\\x00" in item for item in arguments):
                return "Некорректная команда запуска."
            process = subprocess.Popen(
                arguments,
                shell=False,
                close_fds=(os.name != "nt"),
                start_new_session=(os.name == "posix"),
            )
            name = self._executable_name(arguments[0])
            self._processes.setdefault(name, []).append(process)
            return f"Процесс '{name}' запущен (PID {process.pid})"
        except FileNotFoundError:
            logger.warning("Запускаемая программа не найдена.")
            return "Программа не найдена."
        except (ValueError, OSError):
            logger.exception("Не удалось запустить процесс.")
            return "Не удалось запустить процесс. Проверьте команду и права доступа."

    async def terminate_process(self, process_name):
        if not isinstance(process_name, str) or not process_name.strip():
            return "Некорректное имя процесса."
        name = self._executable_name(process_name.strip())
        if not name or len(name) > 128:
            return "Некорректное имя процесса."

        active = [
            process for process in self._processes.get(name, [])
            if process.poll() is None
        ]
        self._processes[name] = active
        if not active:
            return "Нет запущенного этим приложением процесса с таким именем."

        # Terminate only a child process for which we still hold the Popen handle.
        process = active[-1]
        try:
            process.terminate()
            try:
                await asyncio.wait_for(asyncio.to_thread(process.wait, timeout=5), timeout=6)
            except (subprocess.TimeoutExpired, asyncio.TimeoutError):
                process.kill()
                await asyncio.to_thread(process.wait)
            self._processes[name].remove(process)
            return f"Запущенный процесс '{name}' завершён."
        except (OSError, ProcessLookupError):
            logger.exception("Не удалось завершить отслеживаемый процесс.")
            return "Не удалось завершить процесс. Возможно, он уже остановлен или нет прав."
