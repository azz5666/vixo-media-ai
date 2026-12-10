"""SQLite: темы, ролики, лицензии материалов, журнал запусков."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Union

SCHEMA_VERSION = 1

TOPIC_STATUSES = ("new", "researched", "rejected", "used")
VIDEO_STATUSES = (
    "new", "scripted", "voiced", "rendered", "qc_passed", "qc_failed",
    "awaiting_approval", "approved", "rejected", "uploaded", "failed",
)
VIDEO_FIELDS = ("script_path", "audio_path", "video_path", "youtube_id", "qc_report", "error")


def _quoted(values) -> str:
    return ", ".join("'%s'" % v for v in values)


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    category TEXT,
    source_url TEXT,
    score REAL,
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN (%(topic_statuses)s)),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL REFERENCES topics(id),
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN (%(video_statuses)s)),
    script_path TEXT,
    audio_path TEXT,
    video_path TEXT,
    youtube_id TEXT,
    qc_report TEXT,
    error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS asset_licenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL REFERENCES videos(id),
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    source TEXT NOT NULL,
    license TEXT NOT NULL,
    attribution TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stage TEXT NOT NULL,
    video_id INTEGER REFERENCES videos(id),
    ok INTEGER NOT NULL,
    message TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
""" % {"topic_statuses": _quoted(TOPIC_STATUSES), "video_statuses": _quoted(VIDEO_STATUSES)}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(db_path: Union[str, Path]) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> int:
    """Создаёт таблицы, если их нет. Повторный вызов безопасен. Возвращает версию схемы."""
    with conn:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),)
        )
    row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    return int(row["value"])


def add_topic(conn, title, category=None, source_url=None, score=None) -> int:
    title = (title or "").strip()
    if not title:
        raise ValueError("Название темы не может быть пустым")
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO topics (title, category, source_url, score, created_at) VALUES (?, ?, ?, ?, ?)",
            (title, category, source_url, score, _now()),
        )
    return conn.execute("SELECT id FROM topics WHERE title = ?", (title,)).fetchone()["id"]


def create_video(conn, topic_id: int) -> int:
    now = _now()
    with conn:
        cur = conn.execute(
            "INSERT INTO videos (topic_id, created_at, updated_at) VALUES (?, ?, ?)", (topic_id, now, now)
        )
    return cur.lastrowid


def get_video(conn, video_id: int):
    return conn.execute("SELECT * FROM videos WHERE id = ?", (video_id,)).fetchone()


def set_video_status(conn, video_id: int, status: str, **fields: Any) -> None:
    if status not in VIDEO_STATUSES:
        raise ValueError("Неизвестный статус ролика %r (допустимые: %s)" % (status, ", ".join(VIDEO_STATUSES)))
    bad = sorted(set(fields) - set(VIDEO_FIELDS))
    if bad:
        raise ValueError("Неизвестные поля ролика: %s" % ", ".join(bad))
    if get_video(conn, video_id) is None:
        raise KeyError("Ролик %r не найден" % (video_id,))
    assignments = ["status = ?", "updated_at = ?"] + ["%s = ?" % name for name in fields]
    params = [status, _now()] + list(fields.values()) + [video_id]
    with conn:
        conn.execute("UPDATE videos SET %s WHERE id = ?" % ", ".join(assignments), params)


def add_asset_license(conn, video_id, kind, name, source, license, attribution=None) -> int:
    if not (license or "").strip():
        raise ValueError("Для каждого материала нужна запись о лицензии")
    with conn:
        cur = conn.execute(
            "INSERT INTO asset_licenses (video_id, kind, name, source, license, attribution, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (video_id, kind, name, source, license.strip(), attribution, _now()),
        )
    return cur.lastrowid


def list_asset_licenses(conn, video_id: int) -> List[sqlite3.Row]:
    return conn.execute("SELECT * FROM asset_licenses WHERE video_id = ? ORDER BY id", (video_id,)).fetchall()


def log_run(conn, stage: str, ok: bool, message: str = "", video_id=None) -> None:
    with conn:
        conn.execute(
            "INSERT INTO runs (stage, video_id, ok, message, created_at) VALUES (?, ?, ?, ?, ?)",
            (stage, video_id, 1 if ok else 0, message, _now()),
        )


def recent_runs(conn, limit: int = 20) -> List[sqlite3.Row]:
    return conn.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def counts(conn) -> Dict[str, Dict[str, int]]:
    def grouped(table: str) -> Dict[str, int]:
        rows = conn.execute("SELECT status, COUNT(*) AS n FROM %s GROUP BY status" % table).fetchall()
        return {r["status"]: r["n"] for r in rows}

    return {"topics": grouped("topics"), "videos": grouped("videos")}
