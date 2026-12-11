"""Small, dependency-free JSON persistence helpers.

Writes are atomic: a crash during serialization cannot leave a truncated data file.
"""
import json
import os
import tempfile


def read_json_list(path):
    try:
        with open(path, "r", encoding="utf-8") as stream:
            value = json.load(stream)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError as exc:
        raise ValueError(f"Повреждён JSON-файл: {path}") from exc
    if not isinstance(value, list):
        raise ValueError(f"Ожидался JSON-массив: {path}")
    return value


def write_json_atomic(path, value):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, temporary_path = tempfile.mkstemp(prefix=".rsl-temp-", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_path, path)
    except Exception:
        try:
            os.unlink(temporary_path)
        except OSError:
            pass
        raise
