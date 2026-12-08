import asyncio
import unittest
import sys
import subprocess
from unittest.mock import Mock, patch

from utils.process_manager import ProcessManager

        self.assertEqual(ProcessManager._executable_name(r'C:\Program Files\Python\PYTHON.EXE'), 'python.exe')
class ProcessManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_executable_name_handles_windows_paths_and_case(self):
        command = r'"C:\Program Files\Python\python.exe" -c "print(quoted argument)"'
        self.assertEqual(ProcessManager._executable_name('/usr/bin/Python3'), 'python3')

            [r'C:\Program Files\Python\python.exe', '-c', 'print(quoted argument)']
        command = r'"C:\\Program Files\\Python\\python.exe" -c "print(quoted argument)"'
        self.assertEqual(
            ProcessManager._split_command(command, windows=True),
            [r'C:\\Program Files\\Python\\python.exe', '-c', 'print(quoted argument)']
        )

    async def test_start_uses_argument_list_and_tracks_process(self):
        manager = ProcessManager()
        process = Mock(pid=1234)
        with patch("utils.process_manager.subprocess.Popen", return_value=process) as popen:
            result = await manager.start_process('python -c "print(1)"')
        self.assertIn("запущен", result)
        args, kwargs = popen.call_args
        self.assertEqual(args[0], ["python", "-c", "print(1)"])
        self.assertFalse(kwargs["shell"])
        self.assertTrue(kwargs["close_fds"])
        self.assertEqual(manager._processes["python"], [process])

    async def test_invalid_or_oversized_commands_are_rejected(self):
        manager = ProcessManager()
        self.assertIn("Укажите", await manager.start_process("  "))
        self.assertIn("длинная", await manager.start_process("x" * 4097))
        with patch("utils.process_manager.subprocess.Popen") as popen:
            self.assertIn("Некорректная", await manager.start_process('python "unterminated'))
        popen.assert_not_called()

    async def test_start_parses_quoted_arguments_consistently(self):
        manager = ProcessManager()
        process = Mock(pid=5678)
        command = f'{sys.executable} -c "print(quoted argument)"'
        with patch("utils.process_manager.subprocess.Popen", return_value=process) as popen:
            await manager.start_process(command)
        self.assertEqual(popen.call_args.args[0], [sys.executable, "-c", "print(quoted argument)"])

    async def test_real_child_process_can_be_terminated(self):
        manager = ProcessManager()
        command = f'{sys.executable} -c "import time; time.sleep(30)"'
        result = await manager.start_process(command)
        self.assertIn("запущен", result)
        process_name = manager._executable_name(sys.executable)
        process = manager._processes[process_name][-1]
        try:
            result = await manager.terminate_process(process_name)
            self.assertIn("завершён", result)
            self.assertIsNotNone(process.poll())
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)

    async def test_termination_force_kills_after_grace_period(self):
        manager = ProcessManager()
        process = Mock(pid=9876)
        process.poll.return_value = None
        process.wait.side_effect = [subprocess.TimeoutExpired("python", 5), 0]
        manager._processes["python"] = [process]
        result = await manager.terminate_process("python")
        self.assertIn("завершён", result)
        process.terminate.assert_called_once_with()
        process.kill.assert_called_once_with()
        self.assertEqual(process.wait.call_count, 2)

    async def test_start_prunes_exited_process_handles(self):
        manager = ProcessManager()
        exited = Mock(pid=100)
        exited.poll.return_value = 0
        active = Mock(pid=101)
        active.poll.return_value = None
        manager._processes["python"] = [exited]
        with patch("utils.process_manager.subprocess.Popen", return_value=active):
            await manager.start_process("python -c pass")
        self.assertEqual(manager._processes["python"], [active])

    async def test_terminate_all_stops_every_owned_child(self):
        manager = ProcessManager()
        first = Mock(pid=201)
        second = Mock(pid=202)
        for process in (first, second):
            process.poll.return_value = None
            process.wait.return_value = 0
        manager._processes["python"] = [first, second]
        results = await manager.terminate_all()
        self.assertEqual(len(results), 2)
        first.terminate.assert_called_once_with()
        second.terminate.assert_called_once_with()
        self.assertEqual(manager._processes["python"], [])

    async def test_termination_never_targets_unowned_processes(self):
        manager = ProcessManager()
        with patch("utils.process_manager.subprocess.run") as run:
            result = await manager.terminate_process("python")
        self.assertIn("Нет запущенного", result)
        run.assert_not_called()

    async def test_termination_uses_tracked_process_handle(self):
        manager = ProcessManager()
        process = Mock(pid=1234)
        process.poll.return_value = None
        process.wait.return_value = 0
        manager._processes["python"] = [process]
        result = await manager.terminate_process("python")
        self.assertIn("завершён", result)
        process.terminate.assert_called_once_with()
        process.kill.assert_not_called()
        self.assertEqual(manager._processes["python"], [])


if __name__ == "__main__":
    unittest.main()
