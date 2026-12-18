"""Persistent payment orders. Receipts are verified by an authorized admin."""
import os, sqlite3
from config import DB_PATH
PAYMENT_METHODS=("KBZPay","WavePay","AYA Pay","Manual Payment")
def _conn():
    os.makedirs(os.path.dirname(DB_PATH),exist_ok=True)
    c=sqlite3.connect(DB_PATH,timeout=15); c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON"); return c
def init_db():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS payment_orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,tg_user_id INTEGER NOT NULL,package_id INTEGER,
        package_name TEXT NOT NULL,amount INTEGER NOT NULL CHECK(amount>=0),currency TEXT NOT NULL DEFAULT 'MMK',
        duration_days INTEGER NOT NULL,data_limit_gb REAL,server_id INTEGER NOT NULL,method TEXT,
        status TEXT NOT NULL DEFAULT 'awaiting_method',receipt_file_id TEXT,receipt_text TEXT,
        reviewed_by INTEGER,key_db_id INTEGER,created_at TEXT NOT NULL DEFAULT(datetime('now')),
        updated_at TEXT NOT NULL DEFAULT(datetime('now')))""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_payment_orders_user_status ON payment_orders(tg_user_id,status)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_payment_orders_status_created ON payment_orders(status,created_at)")
        c.execute("""CREATE TABLE IF NOT EXISTS payment_methods(
            method TEXT PRIMARY KEY, account_name TEXT NOT NULL DEFAULT '',
            account_number TEXT NOT NULL DEFAULT '', instructions TEXT NOT NULL DEFAULT '',
            qr_file_id TEXT, is_active INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL DEFAULT(datetime('now')))""")
        for method in PAYMENT_METHODS:
            c.execute("INSERT OR IGNORE INTO payment_methods(method) VALUES(?)",(method,))

def create_order(tg_user_id,package_id,package_name,amount,currency,duration_days,data_limit_gb,server_id):
    with _conn() as c:
        x=c.execute("""INSERT INTO payment_orders(tg_user_id,package_id,package_name,amount,currency,duration_days,data_limit_gb,server_id)
        VALUES(?,?,?,?,?,?,?,?)""",(tg_user_id,package_id,package_name,amount,currency,duration_days,data_limit_gb,server_id))
        return x.lastrowid
def get_order(order_id):
    with _conn() as c: return c.execute("SELECT * FROM payment_orders WHERE id=?",(order_id,)).fetchone()
def set_method(order_id,method):
    if method not in PAYMENT_METHODS:return False
    with _conn() as c:
        x=c.execute("UPDATE payment_orders SET method=?,status='awaiting_receipt',updated_at=datetime('now') WHERE id=? AND status='awaiting_method'",(method,order_id))
        return x.rowcount==1
def get_waiting_order(uid):
    with _conn() as c:return c.execute("SELECT * FROM payment_orders WHERE tg_user_id=? AND status='awaiting_receipt' ORDER BY id DESC LIMIT 1",(uid,)).fetchone()
def submit_receipt(order_id,file_id=None,proof_text=""):
    if not file_id and not proof_text:return False
    with _conn() as c:
        x=c.execute("""UPDATE payment_orders SET receipt_file_id=?,receipt_text=?,status='pending_review',updated_at=datetime('now')
        WHERE id=? AND status='awaiting_receipt'""",(file_id,proof_text[:2000],order_id))
        return x.rowcount==1
def review_order(order_id,status,reviewer_id):
    if status not in ("approved","rejected"):raise ValueError("Unsupported status")
    with _conn() as c:
        x=c.execute("UPDATE payment_orders SET status=?,reviewed_by=?,updated_at=datetime('now') WHERE id=? AND status='pending_review'",(status,reviewer_id,order_id))
        return x.rowcount==1
def mark_provision_failed(order_id):
    with _conn() as c:c.execute("UPDATE payment_orders SET status='provision_failed',updated_at=datetime('now') WHERE id=? AND status='approved'",(order_id,))
def attach_key(order_id,key_db_id):
    with _conn() as c:c.execute("UPDATE payment_orders SET key_db_id=?,updated_at=datetime('now') WHERE id=? AND status='approved'",(key_db_id,order_id))
def cancel_order(order_id,uid):
    with _conn() as c:
        x=c.execute("""UPDATE payment_orders SET status='cancelled',updated_at=datetime('now')
        WHERE id=? AND tg_user_id=? AND status IN('awaiting_method','awaiting_receipt')""",(order_id,uid))
        return x.rowcount==1


def list_payment_methods(active_only=False):
    query="SELECT * FROM payment_methods"
    if active_only: query += " WHERE is_active=1"
    with _conn() as c: return c.execute(query+" ORDER BY CASE method WHEN 'KBZPay' THEN 1 WHEN 'WavePay' THEN 2 WHEN 'AYA Pay' THEN 3 ELSE 4 END").fetchall()

def get_payment_method(method):
    with _conn() as c: return c.execute("SELECT * FROM payment_methods WHERE method=?",(method,)).fetchone()

def save_payment_method(method,account_name,account_number,instructions):
    if method not in PAYMENT_METHODS: return False
    with _conn() as c:
        c.execute("""UPDATE payment_methods SET account_name=?,account_number=?,instructions=?,updated_at=datetime('now')
        WHERE method=?""",(account_name[:120],account_number[:120],instructions[:500],method))
        return True

def set_payment_qr(method,qr_file_id):
    if method not in PAYMENT_METHODS:return False
    with _conn() as c:
        c.execute("UPDATE payment_methods SET qr_file_id=?,updated_at=datetime('now') WHERE method=?",(qr_file_id,method))
        return True

def toggle_payment_method(method):
    if method not in PAYMENT_METHODS:return None
    with _conn() as c:
        row=c.execute("SELECT account_name,account_number,is_active FROM payment_methods WHERE method=?",(method,)).fetchone()
        if not row:return None
        enabling=not bool(row["is_active"])
        if enabling and (not row["account_name"].strip() or not row["account_number"].strip()):
            return None
        c.execute("UPDATE payment_methods SET is_active=?,updated_at=datetime('now') WHERE method=?",(1 if enabling else 0,method))
        return enabling
