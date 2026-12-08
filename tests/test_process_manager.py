import asyncio
import unittest
from unittest.mock import Mock, patch

from utils.process_manager import ProcessManager


class ProcessManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_start_uses_argument_list_and_tracks_process(self):
        manager = ProcessManager()
        process = Mock(pid=1234)
        with patch("utils.process_manager.subprocess.Popen", return_value=process) as popen:
            result = await manager.start_process('python -c "print(1)"')
        self.assertIn("запущен", result)
        args, kwargs = popen.call_args
        self.assertEqual(args[0], ["python", "-c", "print(1)"])
        self.assertFalse(kwargs["shell"])
        self.assertEqual(manager._processes["python"], [process])

    async def test_invalid_or_oversized_commands_are_rejected(self):
        manager = ProcessManager()
        self.assertIn("Укажите", await manager.start_process("  "))
        self.assertIn("длинная", await manager.start_process("x" * 4097))
        with patch("utils.process_manager.subprocess.Popen") as popen:
            self.assertIn("Некорректная", await manager.start_process('python "unterminated'))
        popen.assert_not_called()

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
