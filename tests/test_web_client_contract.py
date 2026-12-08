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

    def test_social_and_messaging_surfaces_are_present(self):
        source = HTML.read_text(encoding="utf-8")
        for label in ("СООБЩЕНИЯ", "СООБЩЕСТВА", "Группы и каналы", "Медиа и звонки"):
            self.assertIn(label, source)

if __name__ == "__main__":
    unittest.main()
