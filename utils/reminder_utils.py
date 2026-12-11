"""Profile-aware reminder storage with atomic JSON persistence."""
import logging
from utils.json_storage import read_json_list, write_json_atomic


class Reminder:
    def __init__(self, profile, reminders_file="config/reminder_data.json"):
        self.profile = profile
        self.reminders_file = (
            f"config/profiles/{profile}/reminder_data.json"
            if profile != "default" else reminders_file
        )

    async def set_reminder(self, reminder_text, reminder_time):
        text = str(reminder_text).strip()
        when = str(reminder_time).strip()
        if not text:
            raise ValueError("Текст напоминания не может быть пустым.")
        if not when:
            raise ValueError("Время напоминания не может быть пустым.")
        reminders = read_json_list(self.reminders_file)
        reminders.append({"text": text, "time": when})
        try:
            write_json_atomic(self.reminders_file, reminders)
        except Exception:
            logging.exception("Ошибка при сохранении напоминания.")
            raise

    async def get_reminders(self):
        try:
            return read_json_list(self.reminders_file)
        except Exception:
            logging.exception("Ошибка при чтении напоминаний.")
            raise
