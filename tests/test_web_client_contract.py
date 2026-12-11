import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = ROOT / "web" / "index.html"

class WebClientContractTests(unittest.TestCase):
    def test_demo_does_not_claim_encryption_or_network_delivery(self):
        source = HTML.read_text(encoding="utf-8")
        self.assertIn("Криптография не подключена", source)
        self.assertIn("Сообщения не зашифрованы", source)
        self.assertNotIn("fetch(", source)
        self.assertNotIn("XMLHttpRequest", source)

    def test_user_message_is_inserted_as_text_not_html(self):
        source = HTML.read_text(encoding="utf-8")
        self.assertIn("document.createTextNode(value)", source)
        self.assertNotIn("innerHTML", source)

    def test_local_backup_restore_validates_content_before_replacing_history(self):
        source = HTML.read_text(encoding="utf-8")
        self.assertIn("function validateBackup(value)", source)
        self.assertIn("file.size>5*1024*1024", source)
        self.assertIn("typeof m.text!=='string'", source)
        self.assertIn("if(!confirm('Заменить текущую локальную историю", source)
        self.assertIn("state=imported", source)

    def test_saved_chat_history_is_validated_and_bounded(self):
        source = HTML.read_text(encoding="utf-8")
        self.assertIn("state=raw?validateBackup(JSON.parse(raw))", source)
        self.assertIn("state.chats[active].length>10000", source)
        self.assertIn("value.chats[name].length>10000", source)
        self.assertIn("Object.keys(value.chats)", source)

    def test_social_and_messaging_surfaces_are_present(self):
        source = HTML.read_text(encoding="utf-8")
        for label in ("СООБЩЕНИЯ", "СООБЩЕСТВА", "Группы и каналы", "Медиа и звонки"):
            self.assertIn(label, source)

    def test_local_messages_can_be_edited_and_deleted(self):
        source = HTML.read_text(encoding="utf-8")
        self.assertIn("Изменить", source)
        self.assertIn("Удалить", source)
        self.assertIn("state.chats[active][index].text=clean", source)
        self.assertIn("state.chats[active].splice(index,1)", source)
        self.assertIn("m.edited===true", source)

if __name__ == "__main__":
    unittest.main()
