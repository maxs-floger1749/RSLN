"""Profile-aware note storage with atomic JSON persistence."""
import logging
from utils.json_storage import read_json_list, write_json_atomic


class NoteManager:
    def __init__(self, profile, notes_file="config/notes_data.json"):
        self.profile = profile
        self.notes_file = (
            f"config/profiles/{profile}/notes_data.json"
            if profile != "default" else notes_file
        )

    async def create_note(self, title, text):
        title = str(title).strip()
        if not title:
            raise ValueError("Название заметки не может быть пустым.")
        notes = read_json_list(self.notes_file)
        notes.append({"title": title, "text": str(text)})
        try:
            write_json_atomic(self.notes_file, notes)
        except Exception:
            logging.exception("Ошибка при создании заметки.")
            raise

    async def get_notes(self):
        try:
            return read_json_list(self.notes_file)
        except Exception:
            logging.exception("Ошибка при чтении заметок.")
            raise

    async def delete_note(self, title):
        notes = read_json_list(self.notes_file)
        remaining = [note for note in notes if note.get("title") != title]
        if len(remaining) != len(notes):
            write_json_atomic(self.notes_file, remaining)
        return len(notes) - len(remaining)
