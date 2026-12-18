#!/usr/bin/env python3
"""Re-encrypt server credentials from LEGACY_ENCRYPTION_KEY to ENCRYPTION_KEY.

Create and verify a database backup before running this migration. The update
runs in one SQLite transaction; any decryption error rolls back every change.
"""
import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bot"))

from config import DB_PATH  # noqa: E402
from crypto import decrypt, encrypt  # noqa: E402

SENSITIVE_FIELDS = ("api_url", "cert_sha256", "ssh_password", "ssh_key")


def migrate(db_path: Path, dry_run: bool = False) -> int:
    if not db_path.is_file():
        raise FileNotFoundError(f"Database not found: {db_path}")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"SQLite integrity check failed: {integrity}")

        columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(servers)")
        }
        fields = [field for field in SENSITIVE_FIELDS if field in columns]
        if not fields:
            print("No server credential columns found; nothing to migrate.")
            return 0

        rows = conn.execute(
            "SELECT id, " + ", ".join(fields) + " FROM servers ORDER BY id"
        ).fetchall()
        changes = []
        for row in rows:
            updates = {}
            for field in fields:
                value = row[field]
                if value is None or value == "":
                    continue
                plaintext = decrypt(value)
                replacement = encrypt(plaintext)
                if replacement != value:
                    updates[field] = replacement
            if updates:
                changes.append((row["id"], updates))

        if dry_run:
            print(f"Dry run: {sum(len(u) for _, u in changes)} field(s) across {len(changes)} server record(s) would be re-encrypted.")
            return len(changes)

        with conn:
            for server_id, updates in changes:
                assignments = ", ".join(f"{field}=?" for field in updates)
                values = list(updates.values()) + [server_id]
                conn.execute(
                    f"UPDATE servers SET {assignments} WHERE id=?",
                    values,
                )

        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Post-migration SQLite integrity check failed: {integrity}")
        field_count = sum(len(u) for _, u in changes)
        print(f"Migration complete: re-encrypted {field_count} field(s) across {len(changes)} server record(s).")
        print("Keep LEGACY_ENCRYPTION_KEY until a separate restore test confirms no legacy ciphertext remains.")
        return len(changes)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-path", type=Path, default=Path(DB_PATH))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    migrate(args.db_path, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
