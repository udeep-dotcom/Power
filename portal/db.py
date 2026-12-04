"""SQLite storage. One file, no server. Move to Postgres when traffic justifies it."""
import json
import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.environ.get("PORTAL_DB", os.path.join(os.path.dirname(__file__), "..", "data", "portal.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL,
    lang TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    excerpt TEXT NOT NULL DEFAULT '',
    published_at TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    story_id INTEGER REFERENCES stories(id)
);
CREATE INDEX IF NOT EXISTS idx_articles_story ON articles(story_id);
CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published_at);

CREATE TABLE IF NOT EXISTS stories (
    id INTEGER PRIMARY KEY,
    lang TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    sensitive INTEGER NOT NULL DEFAULT 0,
    sensitive_reason TEXT NOT NULL DEFAULT '',
    owner_interest INTEGER NOT NULL DEFAULT 0,
    summary_json TEXT,
    summarized_article_count INTEGER NOT NULL DEFAULT 0,
    approved_by TEXT,
    approved_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_stories_status ON stories(status);

CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    name TEXT NOT NULL DEFAULT '',
    contact TEXT NOT NULL DEFAULT '',
    lang TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    evidence TEXT NOT NULL DEFAULT '',
    ip_hash TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'new'
);

CREATE TABLE IF NOT EXISTS corrections (
    id INTEGER PRIMARY KEY,
    story_id INTEGER REFERENCES stories(id),
    created_at TEXT NOT NULL,
    text TEXT NOT NULL
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def connect(path: str | None = None) -> sqlite3.Connection:
    path = path or DB_PATH
    if path != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    if path != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")  # website reads while the worker writes
    conn.executescript(SCHEMA)
    return conn


def story_summary(row) -> dict | None:
    return json.loads(row["summary_json"]) if row["summary_json"] else None
