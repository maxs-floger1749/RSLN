import asyncio
import json
import tempfile
import unittest
from unittest.mock import patch

from utils.process_manager import ProcessManager
from pathlib import Path

from utils.calculator import Calculator
from utils.note_utils import NoteManager
from utils.reminder_utils import Reminder


class CalculatorTests(unittest.TestCase):
    def setUp(self):
        self.calculator = Calculator()

    def test_basic_operations(self):
        self.assertEqual(self.calculator.calculate("сколько 5 + 7"), "5 + 7 = 12")
        self.assertEqual(self.calculator.calculate("умножить 6 * 4"), "6 * 4 = 24")
        self.assertIn("Деление на ноль", self.calculator.calculate("разделить 4 / 0"))

    def test_limits_non_finite_and_overflow(self):
        self.assertIn("слишком велик", self.calculator.calculate("степень 2 ** 1001"))
        self.assertIn("конечные числа", self.calculator.calculate("сложить nan + 1"))
        self.assertIn("Ошибка вычислений", self.calculator.calculate("степень 10 ** 1000"))


class JsonManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_notes_create_delete_and_profile_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "notes.json"
            manager = NoteManager("default", str(path))
            await manager.create_note("Тест", "Содержимое")
            self.assertEqual(await manager.get_notes(), [{"title": "Тест", "text": "Содержимое"}])
            self.assertEqual(await manager.delete_note("Тест"), 1)
            self.assertEqual(await manager.get_notes(), [])

    async def test_reminders_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "reminders.json"
            manager = Reminder("default", str(path))
            await manager.set_reminder("Позвонить", "2026-12-09 10:00")
            self.assertEqual(await manager.get_reminders(), [
                {"text": "Позвонить", "time": "2026-12-09 10:00"}
            ])

    async def test_empty_values_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = NoteManager("default", str(Path(directory) / "notes.json"))
            with self.assertRaises(ValueError):
                await manager.create_note(" ", "body")
            reminder = Reminder("default", str(Path(directory) / "reminders.json"))
            with self.assertRaises(ValueError):
                await reminder.set_reminder("", "tomorrow")


class ProcessManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_process_termination_rejects_shell_metacharacters(self):
        manager = ProcessManager()
        with patch("utils.process_manager.subprocess.run") as run:
            result = await manager.terminate_process("python; touch /tmp/pwned")
            self.assertIn("Некорректное имя", result)
            run.assert_not_called()

    async def test_process_launch_uses_shell_false(self):
        manager = ProcessManager()
        with patch("utils.process_manager.subprocess.Popen") as popen:
            result = await manager.start_process("example-program --version")
            self.assertIn("запущен", result)
            popen.assert_called_once()
            self.assertFalse(popen.call_args.kwargs["shell"])


if __name__ == "__main__":
    unittest.main()
