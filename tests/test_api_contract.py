import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class WebApiContractTests(unittest.TestCase):
    def test_contract_documents_opaque_envelope_and_device_revocation(self):
        contract = (ROOT / "docs" / "API_CONTRACT.md").read_text(encoding="utf-8")
        self.assertIn('"ciphertext": "base64url"', contract)
        self.assertIn("DELETE | `/v1/devices/{deviceId}`", contract)
        self.assertIn("Private keys never appear in API responses", contract)
        self.assertIn("no API server or cryptographic protocol is implemented", contract)

    def test_contract_does_not_select_or_invent_crypto(self):
        contract = (ROOT / "docs" / "API_CONTRACT.md").read_text(encoding="utf-8")
                self.assertIn('"protocol": "unselected"', contract)
        self.assertIn("reviewed E2EE library/protocol", contract)
        self.assertIn("never receive plaintext", contract)

if __name__ == "__main__":
    unittest.main()
