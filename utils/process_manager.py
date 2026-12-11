"""Track and stop only processes launched by this manager."""
import asyncio
import logging
import ntpath
import os
import re
import shlex
import subprocess

logger = logging.getLogger(__name__)
_PROCESS_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")


class ProcessManager:
    """Launch processes without a shell and retain handles for safe termination."""

    def __init__(self):
        self._processes = {}

    @staticmethod
    def _executable_name(command):
        return ntpath.basename(os.path.basename(command)).casefold()

    @staticmethod
    def _split_command(command, windows=None):
        """Split a command line while preserving backslashes in Windows paths."""
        if windows is None:
            windows = os.name == "nt"
        lexer = shlex.shlex(command, posix=True)
        lexer.whitespace_split = True
        lexer.commenters = ""
        if windows:
            # Backslashes are path separators on Windows, not shell escape characters.
            lexer.escape = ""
        return list(lexer)

    async def start_process(self, process_name):
        if not isinstance(process_name, str) or not process_name.strip():
            return "Укажите имя программы."
        if len(process_name) > 4096:
            return "Команда запуска слишком длинная."
        try:
            arguments = self._split_command(process_name)
            if not arguments or any("\x00" in item for item in arguments):
                return "Некорректная команда запуска."
            process = subprocess.Popen(
                arguments,
                shell=False,
                close_fds=True,
                start_new_session=(os.name == "posix"),
            )
            name = self._executable_name(arguments[0])
            # Drop exited handles so repeated short-lived launches do not grow memory forever.
            tracked = [item for item in self._processes.get(name, []) if item.poll() is None]
            tracked.append(process)
            self._processes[name] = tracked
            return f"Процесс '{name}' запущен (PID {process.pid})"
        except FileNotFoundError:
            logger.warning("Запускаемая программа не найдена.")
            return "Программа не найдена."
        except ValueError:
            return "Некорректная команда запуска."
        except OSError:
            logger.exception("Не удалось запустить процесс.")
            return "Не удалось запустить процесс. Проверьте команду и права доступа."

    async def terminate_process(self, process_name):
        if not isinstance(process_name, str) or not process_name.strip():
            return "Некорректное имя процесса."
        if not _PROCESS_NAME.fullmatch(process_name.strip()):
            return "Некорректное имя процесса. Разрешены буквы, цифры, точка, дефис и подчёркивание."
        name = self._executable_name(process_name.strip())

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

    async def terminate_all(self):
        """Gracefully stop every still-running child process owned by this manager."""
        results = []
        for name in list(self._processes):
            active_count = sum(1 for process in self._processes[name] if process.poll() is None)
            for _ in range(active_count):
                results.append(await self.terminate_process(name))
        return results
