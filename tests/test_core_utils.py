import asyncio
import json
import tempfile
import unittest
from unittest.mock import patch

from utils.process_manager import ProcessManager
from utils.file_manager import FileManager
from utils.code_editor import CodeEditor
from utils.code_runner import CodeRunner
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


class WorkspaceBoundaryTests(unittest.IsolatedAsyncioTestCase):
    def test_file_manager_rejects_invalid_read_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            for invalid in (0, -1, True, 1.5, "1024"):
                with self.subTest(value=invalid):
                    with self.assertRaises(ValueError):
                        FileManager(str(Path(directory) / "workspace"), max_read_bytes=invalid)

    async def test_file_manager_enforces_utf8_byte_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"
            manager = FileManager(str(workspace), max_read_bytes=4)
            exact = workspace / "exact.txt"
            exact.write_text("éé", encoding="utf-8")
            oversized = workspace / "oversized.txt"
            oversized.write_text("ééa", encoding="utf-8")
            self.assertIn("éé", await manager.read_file("exact.txt"))
            self.assertIn("слишком большой", await manager.read_file("oversized.txt"))

    async def test_file_manager_rejects_directories_as_files(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"
            manager = FileManager(str(workspace))
            (workspace / "folder").mkdir()
            self.assertIn("обычным файлом", await manager.read_file("folder"))

    async def test_file_manager_blocks_symlink_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "workspace"
            workspace.mkdir()
            outside = root / "outside.txt"
            outside.write_text("secret", encoding="utf-8")
            link = workspace / "outside-link.txt"
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks are unavailable on this platform")
            manager = FileManager(str(workspace))
            self.assertIn("только", await manager.read_file("outside-link.txt"))
            self.assertIn("только", await manager.delete_file("outside-link.txt"))
            self.assertTrue(outside.exists())

    async def test_file_manager_blocks_paths_outside_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"
            manager = FileManager(str(workspace))
            outside = Path(directory) / "outside.txt"
            outside.write_text("do not touch", encoding="utf-8")
            self.assertIn("только", await manager.read_file(str(outside)))
            self.assertIn("только", await manager.delete_file(str(outside)))
            self.assertTrue(outside.exists())

    async def test_file_manager_never_overwrites_existing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = FileManager(str(Path(directory) / "workspace"))
            created = await manager.create_file("notes.txt")
            self.assertIn("создан", created)
            target = Path(directory) / "workspace" / "notes.txt"
            target.write_text("keep me", encoding="utf-8")
            self.assertIn("уже существует", await manager.create_file("notes.txt"))
            self.assertEqual(target.read_text(encoding="utf-8"), "keep me")

    def test_code_editor_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            editor = CodeEditor(str(Path(directory) / "workspace"))
            result = editor.create_code("../outside.py", "print('x')")
            self.assertIn("только имя файла", result)
            self.assertFalse((Path(directory) / "outside.py").exists())

    def test_code_runner_rejects_outside_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory) / "workspace"
            runner = CodeRunner(str(workspace))
            outside = Path(directory) / "outside.py"
            outside.write_text("print('x')", encoding="utf-8")
            self.assertIn("только", runner.run_code(str(outside)))


if __name__ == "__main__":
    unittest.main()
