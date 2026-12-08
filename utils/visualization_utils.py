"""Generate local chart images using Matplotlib."""
import base64
import logging
import os
import tempfile
from io import BytesIO

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

logger = logging.getLogger(__name__)


class DataVisualizer:
    def __init__(self, image_dir="visualizations"):
        self.image_dir = image_dir
        os.makedirs(self.image_dir, exist_ok=True)

    def create_plot(self, data, data_type, labels=None):
        if not isinstance(data, (list, tuple)) or not data:
            return "Нет данных для построения графика."
        if len(data) > 10000:
            return "Слишком много точек: максимум 10000."
        try:
            values = [float(value) for value in data]
            if not all(__import__("math").isfinite(value) for value in values):
                return "Данные должны содержать только конечные числа."
            if labels is not None and (not isinstance(labels, (list, tuple)) or len(labels) != len(values)):
                return "Количество подписей должно совпадать с количеством значений."
            if data_type == "line":
                self._create_line_plot(values, labels)
            elif data_type == "bar":
                self._create_bar_plot(values, labels)
            else:
                return f"Тип графика '{data_type}' не поддерживается."
            return "График успешно создан: " + self._save_plot()
        except (TypeError, ValueError, OverflowError) as exc:
            logger.warning("Некорректные данные графика: %s", exc)
            return f"Некорректные данные: {exc}"
        except Exception as exc:
            logger.exception("Ошибка при построении графика.")
            return f"Ошибка при построении графика: {exc}"
        finally:
            plt.close("all")

    def _create_line_plot(self, data, labels=None):
        plt.figure(figsize=(10, 6))
        plt.plot(labels if labels is not None else range(len(data)), data)
        plt.xlabel("X")
        plt.ylabel("Y")
        plt.title("Line Plot")
        plt.grid(True, alpha=0.25)

    def _create_bar_plot(self, data, labels=None):
        plt.figure(figsize=(10, 6))
        plt.bar(labels if labels is not None else range(len(data)), data)
        plt.xlabel("X")
        plt.ylabel("Y")
        plt.title("Bar Chart")

    def _save_plot(self):
        buffer = BytesIO()
        plt.savefig(buffer, format="png", bbox_inches="tight")
        buffer.seek(0)
        fd, filepath = tempfile.mkstemp(prefix="plot_", suffix=".png", dir=self.image_dir)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(buffer.read())
        except Exception:
            try:
                os.unlink(filepath)
            except OSError:
                pass
            raise
        return filepath
