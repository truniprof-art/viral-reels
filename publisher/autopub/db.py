"""SQLite storage. One row per (video, platform) job with UNIQUE(video_id, platform):
the database itself makes it impossible to queue the same video twice for a platform.
WAL mode + short transactions -> survives restarts and power loss."""
import json
import sqlite3
import threading
from datetime import datetime, timezone

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS videos (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  source TEXT NOT NULL,
  url TEXT,
  local_path TEXT NOT NULL,
  sha256 TEXT,
  manifest TEXT NOT NULL,
  created_at TEXT NOT NULL,
  scheduled_at TEXT,
  ingested_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY,
  video_id INTEGER NOT NULL REFERENCES videos(id),
  platform TEXT NOT NULL,
  state TEXT NOT NULL,          -- waiting|retry|uploading|processing|publishing|published|failed|needs_attention|skipped
  attempts INTEGER NOT NULL DEFAULT 0,
  next_try_at TEXT,
  remote_id TEXT,
  remote_url TEXT,
  session TEXT,                 -- upload session / container id, kept for crash recovery (not a secret)
  last_error TEXT,
  started_at TEXT,
  updated_at TEXT NOT NULL,
  published_at TEXT,
  UNIQUE(video_id, platform)
);
CREATE INDEX IF NOT EXISTS jobs_due ON jobs(state, next_try_at);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY,
  ts TEXT NOT NULL,
  level TEXT NOT NULL,
  video_id INTEGER,
  platform TEXT,
  message TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS secrets (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS seen_manifests (name TEXT PRIMARY KEY, seen_at TEXT NOT NULL, note TEXT);
"""

_lock = threading.RLock()
_conn = None


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path=None):
    global _conn
    with _lock:
        if _conn is None:
            config.ensure_dirs()
            _conn = sqlite3.connect(str(path or config.DB_PATH), check_same_thread=False, isolation_level=None)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA journal_mode=WAL")
            _conn.execute("PRAGMA synchronous=FULL")
            _conn.execute("PRAGMA foreign_keys=ON")
            _conn.executescript(SCHEMA)
            for k, v in config.DEFAULT_SETTINGS.items():
                _conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (k, v))
        return _conn


def reset_for_tests(path):
    global _conn
    with _lock:
        if _conn is not None:
            _conn.close()
        _conn = None
        return connect(path)


class tx:
    """with tx() as c: ...  -> one atomic transaction (BEGIN IMMEDIATE)."""
    def __enter__(self):
        _lock.acquire()
        self.c = connect()
        self.c.execute("BEGIN IMMEDIATE")
        return self.c

    def __exit__(self, et, ev, tb):
        try:
            self.c.execute("COMMIT" if et is None else "ROLLBACK")
        finally:
            _lock.release()
        return False


def q(sql, args=()):
    with _lock:
        return connect().execute(sql, args).fetchall()


def q1(sql, args=()):
    r = q(sql, args)
    return r[0] if r else None


def run(sql, args=()):
    with _lock:
        return connect().execute(sql, args)


# ---------- settings / secrets ----------
def get_setting(key):
    r = q1("SELECT value FROM settings WHERE key=?", (key,))
    return r["value"] if r else config.DEFAULT_SETTINGS.get(key, "")


def set_setting(key, value):
    run("INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))


def get_secret(key):
    r = q1("SELECT value FROM secrets WHERE key=?", (key,))
    return r["value"] if r else None


def set_secret(key, value):
    from . import logutil
    logutil.register_secret(value)
    run("INSERT INTO secrets(key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
        (key, value, now_iso()))


def secret_meta(key):
    r = q1("SELECT updated_at FROM secrets WHERE key=?", (key,))
    return r["updated_at"] if r else None


# ---------- events ----------
def event(message, level="info", video_id=None, platform=None):
    from . import logutil
    message = logutil.redact(str(message))[:2000]
    run("INSERT INTO events(ts, level, video_id, platform, message) VALUES (?, ?, ?, ?, ?)",
        (now_iso(), level, video_id, platform, message))
    logutil.log.log({"info": 20, "warn": 30, "error": 40}.get(level, 20),
                    "%s%s%s", f"[v{video_id}] " if video_id else "", f"[{platform}] " if platform else "", message)


def manifest_of(video_row):
    return json.loads(video_row["manifest"])
