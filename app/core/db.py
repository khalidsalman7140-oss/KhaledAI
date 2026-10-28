"""قاعدة بيانات SQLite: الإعدادات، سجل الأوامر، أحداث الأمان، سجل التطبيقات."""
import json
import sqlite3
import threading
from contextlib import contextmanager

from .errors import DatabaseError
from .logger import get_logger
from .paths import DB_PATH, DATA_DIR, ensure_directories

log = get_logger("db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS command_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,           -- voice / keyboard / dashboard / telegram
    raw_text TEXT,
    intent TEXT,
    status TEXT NOT NULL,           -- success / failed / denied
    detail TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS security_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    severity TEXT NOT NULL,         -- info / warning / critical
    category TEXT NOT NULL,
    message TEXT NOT NULL,
    path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS app_registry (
    name TEXT PRIMARY KEY,
    executable_path TEXT,
    aliases TEXT,                   -- JSON list
    enabled INTEGER DEFAULT 1
);
"""

_lock = threading.Lock()


@contextmanager
def get_conn():
    """اتصال آمن مع SQLite مع قفل للـ threads."""
    ensure_directories()
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        with _lock:
            yield conn
            conn.commit()
    except sqlite3.Error as e:
        conn.rollback()
        log.error("Database error: %s", e)
        raise DatabaseError(str(e)) from e
    finally:
        conn.close()


def init_db() -> None:
    """ينشئ الجداول إن لم تكن موجودة."""
    with get_conn() as conn:
        conn.executescript(_SCHEMA)
    log.info("Database initialized at %s", DB_PATH)


# ---------- Settings ----------
def get_setting(key: str, default=None):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
    if row is None:
        return default
    try:
        return json.loads(row["value"])
    except (json.JSONDecodeError, TypeError):
        return row["value"]


def set_setting(key: str, value) -> None:
    payload = json.dumps(value, ensure_ascii=False)
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO settings (key, value, updated_at)
               VALUES (?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(key) DO UPDATE SET value=excluded.value,
               updated_at=CURRENT_TIMESTAMP""",
            (key, payload),
        )


# ---------- Command history ----------
def log_command(source: str, raw_text: str, intent: str,
                status: str, detail: str = "") -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO command_history (source, raw_text, intent, status, detail)
               VALUES (?, ?, ?, ?, ?)""",
            (source, raw_text, intent, status, detail),
        )
        return cur.lastrowid


def get_recent_commands(limit: int = 20) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT * FROM command_history
               ORDER BY created_at DESC, id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


# ---------- Security events ----------
def add_security_event(severity: str, category: str,
                       message: str, path: str = None) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO security_events (severity, category, message, path)
               VALUES (?, ?, ?, ?)""",
            (severity, category, message, path),
        )
        return cur.lastrowid


def get_security_events(limit: int = 50) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT * FROM security_events
               ORDER BY created_at DESC, id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


# ---------- Application registry ----------
def register_app(name: str, executable_path: str = None,
                 aliases: list = None, enabled: bool = True) -> None:
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO app_registry (name, executable_path, aliases, enabled)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(name) DO UPDATE SET
               executable_path=excluded.executable_path,
               aliases=excluded.aliases, enabled=excluded.enabled""",
            (name, executable_path,
             json.dumps(aliases or [], ensure_ascii=False),
             1 if enabled else 0),
        )


def get_registered_apps() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM app_registry WHERE enabled = 1"
        ).fetchall()
    apps = []
    for r in rows:
        d = dict(r)
        try:
            d["aliases"] = json.loads(d["aliases"] or "[]")
        except json.JSONDecodeError:
            d["aliases"] = []
        apps.append(d)
    return apps
