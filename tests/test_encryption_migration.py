import importlib
import importlib.util
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bot"))


class EncryptionMigrationTests(unittest.TestCase):
    def setUp(self):
        os.environ["ENCRYPTION_KEY"] = "ci-primary-encryption-key-that-is-long"
        os.environ["LEGACY_ENCRYPTION_KEY"] = "ci-legacy-encryption-key-that-is-long"
        import crypto
        self.crypto = importlib.reload(crypto)
        spec = importlib.util.spec_from_file_location(
            "migrate_encryption_key", ROOT / "scripts" / "migrate-encryption-key.py"
        )
        self.migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.migration)
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "bot.db"
        legacy = self.crypto._fernet_for(os.environ["LEGACY_ENCRYPTION_KEY"])
        self.old_ciphertext = "enc::" + legacy.encrypt(b"old-outline-api").decode("ascii")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "CREATE TABLE servers (id INTEGER PRIMARY KEY, api_url TEXT, "
                "cert_sha256 TEXT, ssh_password TEXT, ssh_key TEXT)"
            )
            conn.execute(
                "INSERT INTO servers VALUES (1, ?, ?, NULL, NULL)",
                (self.old_ciphertext, self.old_ciphertext),
            )

    def tearDown(self):
        self.tmp.cleanup()

    def test_migration_reencrypts_legacy_fields_with_primary_key(self):
        self.migration.migrate(self.db_path)
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT api_url, cert_sha256 FROM servers WHERE id=1").fetchone()
        self.assertNotEqual(row[0], self.old_ciphertext)
        self.assertEqual(self.crypto.decrypt(row[0]), "old-outline-api")
        os.environ["LEGACY_ENCRYPTION_KEY"] = ""
        self.crypto = importlib.reload(self.crypto)
        self.assertEqual(self.crypto.decrypt(row[0]), "old-outline-api")

    def test_dry_run_does_not_modify_database(self):
        self.migration.migrate(self.db_path, dry_run=True)
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT api_url FROM servers WHERE id=1").fetchone()
        self.assertEqual(row[0], self.old_ciphertext)


if __name__ == "__main__":
    unittest.main()
