import asyncio
import unittest

from utils.async_loop import AsyncLoopThread


class AsyncLoopThreadTests(unittest.TestCase):
    def test_runs_multiple_coroutines_on_same_managed_loop(self):
        runner = AsyncLoopThread()
        try:
            async def current_loop_id():
                return id(asyncio.get_running_loop())

            first = runner.run(current_loop_id())
            second = runner.run(current_loop_id())
            self.assertEqual(first, second)
        finally:
            runner.stop()

    def test_propagates_coroutine_exceptions(self):
        runner = AsyncLoopThread()
        try:
            async def fail():
                raise ValueError("expected")

            with self.assertRaisesRegex(ValueError, "expected"):
                runner.run(fail())
        finally:
            runner.stop()

    def test_rejects_work_after_shutdown(self):
        runner = AsyncLoopThread()
        runner.stop()
        async def no_op():
            return None
        with self.assertRaisesRegex(RuntimeError, "остановлен"):
            runner.run(no_op())


if __name__ == "__main__":
    unittest.main()
