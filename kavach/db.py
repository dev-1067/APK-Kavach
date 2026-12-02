"""SQLite storage."""
import os
import sqlite3
from pathlib import Path

DB = Path(os.environ.get("KAVACH_DB", Path(__file__).resolve().parent.parent / "data" / "kavach.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, phone TEXT, pw TEXT, lang TEXT DEFAULT 'en',
  created REAL, demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, created REAL);
CREATE TABLE IF NOT EXISTS scans(id INTEGER PRIMARY KEY, user_id INTEGER, created REAL, filename TEXT, source TEXT, sha256 TEXT,
  label TEXT, package TEXT, verdict TEXT, score INTEGER, cert TEXT, tg TEXT, hosts TEXT, report TEXT, status TEXT DEFAULT 'new');
CREATE INDEX IF NOT EXISTS scans_user ON scans(user_id, created);
CREATE INDEX IF NOT EXISTS scans_sha ON scans(sha256);
CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY, scan_id INTEGER, user_id INTEGER, created REAL, action TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS family(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, phone TEXT, relation TEXT, created REAL);
CREATE TABLE IF NOT EXISTS blocklist(sha256 TEXT PRIMARY KEY, reason TEXT, created REAL, reports INTEGER DEFAULT 1);
"""


class _Conn(sqlite3.Connection):
    def __exit__(self, *a):
        try:
            return super().__exit__(*a)
        finally:
            self.close()


def conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, factory=_Conn, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA foreign_keys=ON")
    return c


def init():
    with conn() as c:
        c.executescript(SCHEMA)
