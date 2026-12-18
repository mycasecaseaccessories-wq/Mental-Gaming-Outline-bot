import base64
import hashlib
import importlib
import os
import sys
import unittest

from cryptography.fernet import Fernet

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bot"))


class CryptoMigrationTests(unittest.TestCase):
    def setUp(self):
        os.environ["ENCRYPTION_KEY"] = "ci-primary-encryption-key-that-is-long"
        os.environ["LEGACY_ENCRYPTION_KEY"] = "ci-legacy-encryption-key-that-is-long"
        import crypto
        self.crypto = importlib.reload(crypto)

    def test_new_values_use_primary_key_and_round_trip(self):
        encrypted = self.crypto.encrypt("outline-api-secret")
        self.assertTrue(encrypted.startswith("enc::"))
        self.assertEqual(self.crypto.decrypt(encrypted), "outline-api-secret")

    def test_old_values_decrypt_with_legacy_key(self):
        secret = os.environ["LEGACY_ENCRYPTION_KEY"]
        key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())
        old_ciphertext = "enc::" + Fernet(key).encrypt(b"legacy-outline-secret").decode("ascii")
        self.assertEqual(self.crypto.decrypt(old_ciphertext), "legacy-outline-secret")

    def test_plaintext_legacy_values_remain_readable(self):
        self.assertEqual(self.crypto.decrypt("legacy-plaintext"), "legacy-plaintext")


if __name__ == "__main__":
    unittest.main()
