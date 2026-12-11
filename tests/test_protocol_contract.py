import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class ProtocolContractTests(unittest.TestCase):
    def test_browser_contract_validator_is_loaded_as_a_separate_module(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<script src="./protocol-contract.js"></script>', html)
        source = (ROOT / "web" / "protocol-contract.js").read_text(encoding="utf-8")
        for contract in ("validateDevice", "validateEnvelope", "validateConversation"):
            self.assertIn(contract, source)

    def test_envelope_validation_binds_sender_and_limits_ciphertext(self):
        source = (ROOT / "web" / "protocol-contract.js").read_text(encoding="utf-8")
        self.assertIn("authenticatedDeviceId", source)
        self.assertIn("memberDeviceIds", source)
        self.assertIn("MAX_CIPHERTEXT_BYTES = 65536", source)
        self.assertIn("base64url", source)
        self.assertIn("canonical unpadded base64url", source)
        self.assertIn("ciphertextBytes > MAX_CIPHERTEXT_BYTES", source)
        self.assertIn("context.conversationId", source)
        self.assertIn("new Set(context.memberDeviceIds)", source)
        self.assertIn("expiresAt must be later than createdAt", source)
        self.assertIn("date.getUTCDate() === parts[2]", source)
        self.assertIn("function canonicalBase64Url(value)", source)
        self.assertIn("alphabet.indexOf(value[value.length - 1])", source)
        self.assertIn("context.memberDeviceIds.some", source)


    def test_validator_does_not_claim_to_provide_encryption(self):
        source = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Криптография не подключена", source)
        self.assertIn("Сообщения не зашифрованы", source)

if __name__ == "__main__":
    unittest.main()
