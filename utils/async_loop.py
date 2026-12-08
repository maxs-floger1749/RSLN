"""A single long-lived asyncio event loop for synchronous GUI applications."""
import asyncio
import logging
import threading

logger = logging.getLogger(__name__)


class AsyncLoopThread:
    def __init__(self, name="rsl-asyncio"):
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run_loop, name=name, daemon=True)
        self._loop = None
        self._thread.start()
        if not self._ready.wait(timeout=5):
            raise RuntimeError("Не удалось запустить фоновый asyncio loop.")

    def _run_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._ready.set()
        try:
            loop.run_forever()
        finally:
            pending = asyncio.all_tasks(loop)
            for task in pending:
                task.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()
            asyncio.set_event_loop(None)

    def run(self, coroutine, timeout=None):
        if not asyncio.iscoroutine(coroutine):
            raise TypeError("Ожидается coroutine object.")
        if self._loop is None or not self._thread.is_alive() or not self._loop.is_running():
            coroutine.close()
            raise RuntimeError("Фоновый asyncio loop уже остановлен.")
        future = asyncio.run_coroutine_threadsafe(coroutine, self._loop)
        return future.result(timeout=timeout)

    def stop(self, timeout=3):
        loop = self._loop
        if loop is not None and loop.is_running():
            loop.call_soon_threadsafe(loop.stop)
        if self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=timeout)
            if self._thread.is_alive():
                logger.warning("Asyncio loop не завершился за отведённое время.")
