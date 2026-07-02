import sqlite3
import os
from config import DB_PATH


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS servers (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL,
            api_url         TEXT    NOT NULL DEFAULT '',
            cert_sha256     TEXT    NOT NULL DEFAULT '',
            connection_type TEXT    NOT NULL DEFAULT 'api',
            ssh_host        TEXT,
            ssh_port        INTEGER DEFAULT 22,
            ssh_user        TEXT,
            ssh_password    TEXT,
            ssh_key         TEXT,
            created_at      TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS keys (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            server_id     INTEGER NOT NULL,
            key_id        TEXT    NOT NULL,
            name          TEXT,
            data_limit_gb REAL,
            expiry_date   TEXT,
            created_at    TEXT    DEFAULT (datetime('now')),
            is_disabled   INTEGER DEFAULT 0,
            FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE
        );
        """)
    _migrate()


def _migrate():
    """Add new columns to existing tables if they don't exist yet."""
    new_server_cols = [
        ("connection_type", "TEXT NOT NULL DEFAULT 'api'"),
        ("ssh_host",        "TEXT"),
        ("ssh_port",        "INTEGER DEFAULT 22"),
        ("ssh_user",        "TEXT"),
        ("ssh_password",    "TEXT"),
        ("ssh_key",         "TEXT"),
    ]
    conn = get_conn()
    existing = {row[1] for row in conn.execute("PRAGMA table_info(servers)")}
    for col, definition in new_server_cols:
        if col not in existing:
            try:
                conn.execute(f"ALTER TABLE servers ADD COLUMN {col} {definition}")
                conn.commit()
            except Exception:
                pass
    conn.close()


# ── Servers ────────────────────────────────────────────────────────────────

def add_server(
    name: str,
    api_url: str,
    cert_sha256: str,
    connection_type: str = "api",
    ssh_host: str | None = None,
    ssh_port: int = 22,
    ssh_user: str | None = None,
    ssh_password: str | None = None,
    ssh_key: str | None = None,
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO servers
               (name, api_url, cert_sha256, connection_type,
                ssh_host, ssh_port, ssh_user, ssh_password, ssh_key)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (name, api_url, cert_sha256, connection_type,
             ssh_host, ssh_port, ssh_user, ssh_password, ssh_key),
        )
        return cur.lastrowid


def get_servers():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM servers ORDER BY id").fetchall()


def get_server(server_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM servers WHERE id = ?", (server_id,)
        ).fetchone()


def delete_server(server_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM servers WHERE id = ?", (server_id,))


# ── Keys ───────────────────────────────────────────────────────────────────

def add_key_record(
    server_id: int,
    key_id: str,
    name: str,
    data_limit_gb=None,
    expiry_date=None,
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO keys
               (server_id, key_id, name, data_limit_gb, expiry_date)
               VALUES (?, ?, ?, ?, ?)""",
            (server_id, key_id, name, data_limit_gb, expiry_date),
        )
        return cur.lastrowid


def get_keys_by_server(server_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM keys WHERE server_id = ? ORDER BY id", (server_id,)
        ).fetchall()


def get_key_record_by_vpn_id(server_id: int, key_id: str):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM keys WHERE server_id = ? AND key_id = ?",
            (server_id, key_id),
        ).fetchone()


def delete_key_record_by_vpn_id(server_id: int, key_id: str):
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM keys WHERE server_id = ? AND key_id = ?",
            (server_id, key_id),
        )


def set_key_disabled(server_id: int, key_id: str, disabled: bool):
    with get_conn() as conn:
        conn.execute(
            "UPDATE keys SET is_disabled = ? WHERE server_id = ? AND key_id = ?",
            (1 if disabled else 0, server_id, key_id),
        )


def get_all_tracked_keys():
    """Keys with expiry or data limit — used by scheduler."""
    with get_conn() as conn:
        return conn.execute(
            """SELECT k.*, s.api_url, s.cert_sha256
               FROM keys k
               JOIN servers s ON k.server_id = s.id
               WHERE (k.expiry_date IS NOT NULL OR k.data_limit_gb IS NOT NULL)
               AND k.is_disabled = 0"""
        ).fetchall()
