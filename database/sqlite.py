"""Relational SQLite persistence with lossless legacy JSON/TXT migration."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional

from config import config


SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS app_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS data_migration_sources (
    source_path TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL,
    imported_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS libraries (
    id TEXT PRIMARY KEY,
    subject TEXT NOT NULL,
    name TEXT NOT NULL UNIQUE,
    legacy_file_name TEXT UNIQUE,
    library_type TEXT,
    enabled INTEGER NOT NULL CHECK(enabled IN (0, 1)),
    archived INTEGER NOT NULL CHECK(archived IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    archived_at TEXT,
    extra_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_libraries_subject_status
    ON libraries(subject, archived, enabled);
CREATE TABLE IF NOT EXISTS library_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    library_id TEXT NOT NULL,
    content TEXT NOT NULL,
    normalized_content TEXT NOT NULL,
    sort_order INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(library_id) REFERENCES libraries(id) ON DELETE CASCADE,
    UNIQUE(library_id, sort_order)
);
CREATE INDEX IF NOT EXISTS idx_library_items_lookup
    ON library_items(library_id, normalized_content);

CREATE TABLE IF NOT EXISTS skill_sections (
    source_file TEXT PRIMARY KEY,
    module TEXT,
    section TEXT,
    title TEXT,
    enabled INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0,
    index_entry_json TEXT NOT NULL DEFAULT '{}',
    source_metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS skills (
    id TEXT PRIMARY KEY,
    source_file TEXT NOT NULL,
    module TEXT,
    section TEXT,
    grade TEXT,
    topic TEXT,
    skill TEXT,
    detail TEXT,
    difficulty TEXT,
    enabled INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0,
    extra_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY(source_file) REFERENCES skill_sections(source_file) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_skills_filters
    ON skills(module, section, grade, topic, skill, enabled, sort_order);
CREATE TABLE IF NOT EXISTS skill_question_types (
    skill_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY(skill_id, position),
    FOREIGN KEY(skill_id) REFERENCES skills(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS skill_tags (
    skill_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY(skill_id, position),
    FOREIGN KEY(skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS practice_reports (
    id TEXT PRIMARY KEY,
    position INTEGER NOT NULL,
    created_at TEXT,
    report_date TEXT,
    module TEXT,
    module_label TEXT,
    total_count INTEGER,
    correct_count INTEGER,
    payload_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_practice_reports_history
    ON practice_reports(module, created_at DESC);
CREATE TABLE IF NOT EXISTS practice_report_items (
    report_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    payload_json TEXT NOT NULL,
    PRIMARY KEY(report_id, position),
    FOREIGN KEY(report_id) REFERENCES practice_reports(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS verb_form_sheets (
    sequence INTEGER PRIMARY KEY,
    token_hash TEXT NOT NULL,
    key_json TEXT NOT NULL,
    issued_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS verb_form_mistakes (
    sequence INTEGER NOT NULL REFERENCES verb_form_sheets(sequence),
    base TEXT NOT NULL,
    first_answer TEXT NOT NULL,
    first_at TEXT NOT NULL,
    corrected_at TEXT,
    PRIMARY KEY(sequence, base)
);

CREATE TABLE IF NOT EXISTS word_matching_banks (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    name_key TEXT NOT NULL UNIQUE,
    pairs_json TEXT NOT NULL,
    show_word_bank INTEGER NOT NULL DEFAULT 0 CHECK(show_word_bank IN (0, 1)),
    enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0, 1)),
    archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0, 1) AND (archived = 0 OR enabled = 0))
);
CREATE TABLE IF NOT EXISTS word_matching_attempts (
    id TEXT PRIMARY KEY,
    snapshot_json TEXT NOT NULL,
    expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_word_matching_attempts_expiry
    ON word_matching_attempts(expires_at);

CREATE TABLE IF NOT EXISTS generation_jobs (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    requested_count INTEGER NOT NULL,
    generated_count INTEGER NOT NULL DEFAULT 0,
    request_json TEXT NOT NULL,
    plan_json TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    questions_json TEXT NOT NULL DEFAULT '[]',
    error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_generation_jobs_expiry
    ON generation_jobs(expires_at);

CREATE TABLE IF NOT EXISTS chat_projects (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, instructions TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS chat_threads (
    id TEXT PRIMARY KEY, title TEXT NOT NULL,
    project_id TEXT REFERENCES chat_projects(id), updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_turns (
    id TEXT PRIMARY KEY,
    thread_id TEXT NOT NULL REFERENCES chat_threads(id) ON DELETE CASCADE,
    question TEXT NOT NULL, answer TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK(status IN ('pending','done','failed')),
    started_at INTEGER NOT NULL, attempt TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chat_turns_thread ON chat_turns(thread_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_chat_pending ON chat_turns(thread_id) WHERE status='pending';
CREATE TABLE IF NOT EXISTS chat_sessions (
    digest TEXT PRIMARY KEY, expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_login_limits (
    address TEXT PRIMARY KEY, since INTEGER NOT NULL, failures INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS model_settings (
    id INTEGER PRIMARY KEY CHECK(id = 1),
    selected_model TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS todo_settings (
    id INTEGER PRIMARY KEY CHECK(id = 1),
    timezone TEXT NOT NULL,
    recurrence_horizon_days INTEGER NOT NULL,
    backup_retention INTEGER NOT NULL,
    updated_at TEXT,
    extra_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS todo_subjects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    color TEXT NOT NULL,
    sort_order INTEGER NOT NULL,
    enabled INTEGER NOT NULL CHECK(enabled IN (0, 1)),
    payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS todo_templates (
    id TEXT PRIMARY KEY,
    subject_id TEXT NOT NULL,
    title TEXT NOT NULL,
    start_date TEXT,
    end_date TEXT,
    repeat_kind TEXT NOT NULL,
    active INTEGER NOT NULL CHECK(active IN (0, 1)),
    payload_json TEXT NOT NULL,
    FOREIGN KEY(subject_id) REFERENCES todo_subjects(id)
);
CREATE INDEX IF NOT EXISTS idx_todo_templates_active
    ON todo_templates(active, start_date, end_date);
CREATE TABLE IF NOT EXISTS todo_template_weekdays (
    template_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    weekday INTEGER NOT NULL,
    PRIMARY KEY(template_id, position),
    FOREIGN KEY(template_id) REFERENCES todo_templates(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS todo_tasks (
    id TEXT PRIMARY KEY,
    position INTEGER NOT NULL,
    subject_id TEXT NOT NULL,
    template_id TEXT,
    title TEXT NOT NULL,
    planned_date TEXT NOT NULL,
    lifecycle_status TEXT NOT NULL,
    completed_at TEXT,
    payload_json TEXT NOT NULL,
    FOREIGN KEY(subject_id) REFERENCES todo_subjects(id),
    FOREIGN KEY(template_id) REFERENCES todo_templates(id)
);
CREATE INDEX IF NOT EXISTS idx_todo_tasks_calendar
    ON todo_tasks(planned_date, lifecycle_status, subject_id);
CREATE TABLE IF NOT EXISTS todo_task_history (
    task_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    event_at TEXT,
    details_json TEXT NOT NULL DEFAULT '{}',
    PRIMARY KEY(task_id, position),
    FOREIGN KEY(task_id) REFERENCES todo_tasks(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS todo_reports (
    record_key TEXT PRIMARY KEY,
    position INTEGER NOT NULL,
    payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS points_ledger (
    record_key TEXT PRIMARY KEY,
    position INTEGER NOT NULL,
    transaction_type TEXT NOT NULL,
    points INTEGER NOT NULL,
    purpose TEXT NOT NULL,
    created_at TEXT,
    payload_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS todo_family_schedule (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    event_date TEXT NOT NULL,
    start_time TEXT,
    location TEXT NOT NULL,
    label TEXT NOT NULL,
    end_time TEXT,
    repeat TEXT NOT NULL DEFAULT 'once',
    repeat_weekdays TEXT NOT NULL DEFAULT '[]',
    end_date TEXT,
    repeat_month_day TEXT
);
CREATE TABLE IF NOT EXISTS todo_family_schedule_labels (
    label TEXT PRIMARY KEY,
    used_order INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_todo_family_schedule_date
    ON todo_family_schedule(event_date, start_time, id);

CREATE TABLE IF NOT EXISTS reading_books (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    age_level TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT 'English',
    pdf_asset TEXT NOT NULL,
    cover_asset TEXT,
    pdf_sha256 TEXT NOT NULL UNIQUE,
    page_count INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('draft', 'published', 'archived')),
    extraction_status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    extra_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_reading_books_status
    ON reading_books(status, updated_at DESC);
CREATE TABLE IF NOT EXISTS reading_chapters (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL,
    title TEXT NOT NULL,
    start_page INTEGER NOT NULL,
    end_page INTEGER NOT NULL,
    sort_order INTEGER NOT NULL,
    detection_source TEXT NOT NULL,
    confidence REAL NOT NULL DEFAULT 0,
    content_text TEXT NOT NULL DEFAULT '',
    extra_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY(book_id) REFERENCES reading_books(id) ON DELETE CASCADE,
    UNIQUE(book_id, sort_order)
);
CREATE INDEX IF NOT EXISTS idx_reading_chapters_book
    ON reading_chapters(book_id, sort_order);
CREATE TABLE IF NOT EXISTS reading_sessions (
    id TEXT PRIMARY KEY,
    access_token_hash TEXT NOT NULL,
    book_id TEXT NOT NULL,
    chapter_ids_json TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('active', 'completed', 'abandoned')),
    question_count INTEGER NOT NULL,
    question_focus TEXT NOT NULL DEFAULT 'mixed' CHECK(question_focus IN ('main_idea', 'detail', 'mixed')),
    overall_level TEXT,
    student_summary TEXT,
    parent_summary TEXT,
    evaluation_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    preparation_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY(book_id) REFERENCES reading_books(id)
);
CREATE INDEX IF NOT EXISTS idx_reading_sessions_history
    ON reading_sessions(created_at DESC, book_id);
CREATE TABLE IF NOT EXISTS reading_session_questions (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    question_type TEXT NOT NULL,
    purpose TEXT NOT NULL DEFAULT '',
    reference_answer TEXT NOT NULL DEFAULT '',
    evidence_json TEXT NOT NULL DEFAULT '[]',
    child_answer TEXT,
    input_mode TEXT,
    feedback TEXT,
    understanding_level TEXT,
    parent_note TEXT,
    follow_up_question TEXT,
    follow_up_answer TEXT,
    follow_up_feedback TEXT,
    answered_at TEXT,
    extra_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY(session_id) REFERENCES reading_sessions(id) ON DELETE CASCADE,
    UNIQUE(session_id, position)
);
CREATE INDEX IF NOT EXISTS idx_reading_questions_session
    ON reading_session_questions(session_id, position);

CREATE TABLE IF NOT EXISTS math_sessions (
    id TEXT PRIMARY KEY,
    access_token_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'completed')),
    question_count INTEGER NOT NULL DEFAULT 10 CHECK(question_count = 10),
    created_at TEXT NOT NULL,
    completed_at TEXT,
    correct_count INTEGER NOT NULL DEFAULT 0,
    independent_correct_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_math_sessions_history ON math_sessions(created_at DESC);
CREATE TABLE IF NOT EXISTS math_session_questions (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    position INTEGER NOT NULL CHECK(position BETWEEN 1 AND 10),
    question_json TEXT NOT NULL,
    hints_used INTEGER NOT NULL DEFAULT 0,
    student_answer TEXT,
    scratch_json TEXT NOT NULL DEFAULT '[]',
    result_json TEXT,
    answered_at TEXT,
    FOREIGN KEY(session_id) REFERENCES math_sessions(id) ON DELETE CASCADE,
    UNIQUE(session_id, position)
);
CREATE INDEX IF NOT EXISTS idx_math_questions_session ON math_session_questions(session_id, position);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def _load(value: str | None, fallback: Any) -> Any:
    if value is None:
        return fallback
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def _stable_key(prefix: str, value: Any, position: int) -> str:
    digest = hashlib.sha256(_dump(value).encode("utf-8")).hexdigest()[:24]
    return f"{prefix}_{position}_{digest}"


class SQLiteDatabase:
    def __init__(self, path: str | Path):
        self.path = Path(path).resolve()
        self._init_lock = threading.Lock()
        self._initialized = False

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.path), timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 15000")
        connection.execute("PRAGMA synchronous = FULL")
        return connection

    def initialize(self) -> None:
        if self._initialized:
            return
        with self._init_lock:
            if self._initialized:
                return
            for attempt in range(6):
                try:
                    with self.connect() as connection:
                        connection.execute("PRAGMA journal_mode = WAL")
                        connection.executescript(SCHEMA)
                        # Both verb tables are created by SCHEMA. This migration is
                        # independent of the Word Matching column upgrade (v13).
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(14, ?)", (_now(),)
                        )
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(1, ?)",
                            (_now(),),
                        )
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(2, ?)",
                            (_now(),),
                        )
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(3, ?)",
                            (_now(),),
                        )
                        reading_session_columns = {
                            row["name"] for row in connection.execute("PRAGMA table_info(reading_sessions)")
                        }
                        if "question_focus" not in reading_session_columns:
                            try:
                                connection.execute(
                                    """ALTER TABLE reading_sessions
                                       ADD COLUMN question_focus TEXT NOT NULL DEFAULT 'mixed'
                                       CHECK(question_focus IN ('main_idea', 'detail', 'mixed'))"""
                                )
                            except sqlite3.OperationalError as exc:
                                if "duplicate column name" not in str(exc).lower():
                                    raise
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(4, ?)",
                            (_now(),),
                        )
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(5, ?)",
                            (_now(),),
                        )
                        if "preparation_json" not in reading_session_columns:
                            try:
                                connection.execute("ALTER TABLE reading_sessions ADD COLUMN preparation_json TEXT NOT NULL DEFAULT '{}'")
                            except sqlite3.OperationalError as exc:
                                if "duplicate column name" not in str(exc).lower():
                                    raise
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(6, ?)", (_now(),)
                        )
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(7, ?)", (_now(),)
                        )
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(8, ?)", (_now(),)
                        )
                        self._migrate_schedule_recurrence(connection)
                        self._migrate_word_matching_visibility(connection)
                        connection.execute(
                            "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES(11, ?)", (_now(),)
                        )
                        if not connection.execute("SELECT 1 FROM schema_migrations WHERE version=12").fetchone():
                            connection.execute("""ALTER TABLE chat_threads ADD COLUMN web_mode TEXT NOT NULL
                                                  DEFAULT 'auto' CHECK(web_mode IN ('auto','off'))""")
                            connection.execute("INSERT INTO schema_migrations(version, applied_at) VALUES(12, ?)", (_now(),))
                        self._migrate_word_matching_status(connection)
                    break
                except sqlite3.OperationalError as exc:
                    if "locked" not in str(exc).lower() or attempt == 5:
                        raise
                    time.sleep(0.05 * (attempt + 1))
            self._initialized = True

    @staticmethod
    def _migrate_schedule_recurrence(connection: sqlite3.Connection) -> None:
        if connection.execute("SELECT 1 FROM schema_migrations WHERE version=9").fetchone():
            return
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(todo_family_schedule)")}
        for column, definition in (
            ("end_time", "TEXT"),
            ("repeat", "TEXT NOT NULL DEFAULT 'once'"),
            ("repeat_weekdays", "TEXT NOT NULL DEFAULT '[]'"),
            ("end_date", "TEXT"),
            ("repeat_month_day", "TEXT"),
        ):
            if column not in columns:
                connection.execute(f"ALTER TABLE todo_family_schedule ADD COLUMN {column} {definition}")
        connection.execute(
            """INSERT OR IGNORE INTO todo_family_schedule_labels(label, used_order)
               SELECT label, MAX(rowid) FROM todo_family_schedule GROUP BY label"""
        )
        connection.execute("INSERT INTO schema_migrations(version, applied_at) VALUES(9, ?)", (_now(),))

    @staticmethod
    def _migrate_word_matching_visibility(connection: sqlite3.Connection) -> None:
        if connection.execute("SELECT 1 FROM schema_migrations WHERE version=10").fetchone():
            return
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(word_matching_banks)")}
        if "show_word_bank" not in columns:
            connection.execute(
                """ALTER TABLE word_matching_banks ADD COLUMN
                   show_word_bank INTEGER NOT NULL DEFAULT 0 CHECK(show_word_bank IN (0, 1))"""
            )
        connection.execute("INSERT INTO schema_migrations(version, applied_at) VALUES(10, ?)", (_now(),))

    @staticmethod
    def _migrate_word_matching_status(connection: sqlite3.Connection) -> None:
        if connection.execute("SELECT 1 FROM schema_migrations WHERE version=13").fetchone():
            return
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(word_matching_banks)")}
        if "enabled" not in columns:
            connection.execute(
                """ALTER TABLE word_matching_banks ADD COLUMN
                   enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0, 1))"""
            )
        if "archived" not in columns:
            connection.execute(
                """ALTER TABLE word_matching_banks ADD COLUMN archived INTEGER NOT NULL DEFAULT 0
                   CHECK(archived IN (0, 1) AND (archived = 0 OR enabled = 0))"""
            )
        connection.execute("INSERT INTO schema_migrations(version, applied_at) VALUES(13, ?)", (_now(),))

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        self.initialize()
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @contextmanager
    def read(self) -> Iterator[sqlite3.Connection]:
        self.initialize()
        connection = self.connect()
        try:
            yield connection
        finally:
            connection.close()


_database_cache: dict[str, SQLiteDatabase] = {}
_database_cache_lock = threading.Lock()


def _cached_database(path: Path) -> SQLiteDatabase:
    key = str(path.resolve())
    with _database_cache_lock:
        database = _database_cache.get(key)
        if database is None:
            database = SQLiteDatabase(path)
            _database_cache[key] = database
    database.initialize()
    return database


def database_for_data_root(data_root: str | Path | None = None) -> SQLiteDatabase:
    root = Path(data_root or config.DATA_DIR).resolve()
    override = os.environ.get("SQLITE_DATABASE_PATH")
    path = Path(override).expanduser().resolve() if override else root / "learning-center.sqlite3"
    return _cached_database(path)


def database_for_todo_root(todo_root: str | Path) -> SQLiteDatabase:
    root = Path(todo_root).resolve()
    configured_todo = Path(config.TODO_DATA_DIR).resolve()
    if root == configured_todo:
        return database_for_data_root(config.DATA_DIR)
    return _cached_database(root / "learning-center.sqlite3")


def infer_chinese_library_type(name: str) -> str | None:
    """Recognize the historical Chinese word lists without rewriting existing rows."""
    for token, kind in (("conj", "conj_fill"), ("idiom", "idiom_fill"), ("word", "word_discrim")):
        if token in name:
            return kind
    return None


class LibraryRepository:
    def __init__(self, database: SQLiteDatabase):
        self.database = database
        self._pending_items: dict[str, list[str]] = {}

    @staticmethod
    def _row_payload(row: sqlite3.Row) -> Dict[str, Any]:
        payload = _load(row["extra_json"], {})
        payload.update({
            "id": row["id"],
            "subject": row["subject"],
            "name": row["name"],
            "file_name": row["legacy_file_name"] or row["name"],
            "enabled": bool(row["enabled"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        })
        kind = row["library_type"]
        if not kind and row["subject"] == "chinese":
            kind = infer_chinese_library_type(row["name"])
        if kind is not None:
            payload["library_type"] = kind
        return payload

    def _upsert_library(self, connection: sqlite3.Connection, item: Dict[str, Any], archived: bool) -> None:
        known = {"id", "subject", "name", "file_name", "library_type", "enabled", "archived", "archived_at", "created_at", "updated_at", "items"}
        extra = {key: value for key, value in item.items() if key not in known}
        connection.execute(
            """
            INSERT INTO libraries(id, subject, name, legacy_file_name, library_type, enabled,
                archived, created_at, updated_at, archived_at, extra_json)
            VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET subject=excluded.subject, name=excluded.name,
                legacy_file_name=CASE
                    WHEN NULLIF(libraries.legacy_file_name, '') IS NULL
                         AND excluded.legacy_file_name=excluded.name THEN libraries.legacy_file_name
                    ELSE excluded.legacy_file_name END,
                library_type=excluded.library_type,
                enabled=excluded.enabled, archived=excluded.archived,
                created_at=excluded.created_at, updated_at=excluded.updated_at,
                archived_at=excluded.archived_at, extra_json=excluded.extra_json
            """,
            (
                str(item["id"]), str(item.get("subject") or "english"), str(item["name"]),
                str(item.get("file_name") or item["name"]), item.get("library_type"),
                0 if archived else int(bool(item.get("enabled"))), int(archived),
                str(item.get("created_at") or _now()), str(item.get("updated_at") or _now()),
                item.get("archived_at") if archived else None, _dump(extra),
            ),
        )

    def _replace_items(self, connection: sqlite3.Connection, library_id: str, items: Iterable[str]) -> None:
        connection.execute("DELETE FROM library_items WHERE library_id = ?", (library_id,))
        now = _now()
        connection.executemany(
            """INSERT INTO library_items(library_id, content, normalized_content, sort_order, created_at, updated_at)
               VALUES(?, ?, ?, ?, ?, ?)""",
            [
                (library_id, value, value.strip().casefold(), position, now, now)
                for position, raw in enumerate(items)
                if (value := str(raw).strip())
            ],
        )

    def replace_registry(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            rows = [row for row in payload.get("libraries", []) if isinstance(row, dict)]
            ids = [str(row["id"]) for row in rows]
            for row in rows:
                self._upsert_library(conn, row, False)
            if ids:
                placeholders = ",".join("?" for _ in ids)
                conn.execute(f"DELETE FROM libraries WHERE archived = 0 AND id NOT IN ({placeholders})", ids)
            else:
                conn.execute("DELETE FROM libraries WHERE archived = 0")
            for row in rows:
                file_name = str(row.get("file_name") or row.get("name"))
                if file_name in self._pending_items:
                    self._replace_items(conn, str(row["id"]), self._pending_items.pop(file_name))
        if connection is not None:
            operation(connection)
        else:
            with self.database.transaction() as conn:
                operation(conn)

    def replace_archive(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            rows = [row for row in payload.get("libraries", []) if isinstance(row, dict)]
            ids = [str(row["id"]) for row in rows]
            for row in rows:
                self._upsert_library(conn, row, True)
                if isinstance(row.get("items"), list):
                    self._replace_items(conn, str(row["id"]), row["items"])
            if ids:
                placeholders = ",".join("?" for _ in ids)
                conn.execute(f"DELETE FROM libraries WHERE archived = 1 AND id NOT IN ({placeholders})", ids)
            else:
                conn.execute("DELETE FROM libraries WHERE archived = 1")
        if connection is not None:
            operation(connection)
        else:
            with self.database.transaction() as conn:
                operation(conn)

    def read_registry(self, *, for_practice: bool = False) -> Dict[str, Any]:
        with self.database.read() as connection:
            rows = connection.execute(
                """SELECT active.*, EXISTS (
                       SELECT 1 FROM libraries other
                       WHERE other.name = active.legacy_file_name AND other.id <> active.id
                   ) AS shadowed_alias
                   FROM libraries active WHERE active.archived = 0 ORDER BY active.created_at, active.id"""
            ).fetchall()
        libraries = []
        for row in rows:
            payload = self._row_payload(row)
            # English and Chinese practice pass file_name between requests. A real
            # display name, even an archived one, must never resolve to a different ID.
            if for_practice and row["shadowed_alias"]:
                payload["file_name"] = payload["name"]
            libraries.append(payload)
        return {"version": 1, "libraries": libraries}

    def read_archive(self) -> Dict[str, Any]:
        with self.database.read() as connection:
            rows = connection.execute("SELECT * FROM libraries WHERE archived = 1 ORDER BY archived_at, id").fetchall()
            result = []
            for row in rows:
                payload = self._row_payload(row)
                payload.update({"enabled": False, "archived": True, "archived_at": row["archived_at"]})
                payload["items"] = [
                    item["content"] for item in connection.execute(
                        "SELECT content FROM library_items WHERE library_id = ? ORDER BY sort_order", (row["id"],)
                    ).fetchall()
                ]
                result.append(payload)
        return {"version": 1, "libraries": result}

    @staticmethod
    def _find_file(connection: sqlite3.Connection, file_name: str) -> sqlite3.Row | None:
        # Use the same effective key as _row_payload, including pre-migration NULLs.
        rows = connection.execute(
            """SELECT id FROM libraries WHERE legacy_file_name = ?
               OR (name = ? AND (legacy_file_name IS NULL OR legacy_file_name = ''))""",
            (file_name, file_name),
        ).fetchall()
        if len(rows) > 1:
            raise ValueError("词库文件名冲突，请先核对历史词库")
        return rows[0] if rows else None

    def get_items(self, file_name: str) -> List[str]:
        with self.database.read() as connection:
            row = self._find_file(connection, file_name)
            if row is None:
                return list(self._pending_items.get(file_name, []))
            return [
                item["content"] for item in connection.execute(
                    "SELECT content FROM library_items WHERE library_id = ? ORDER BY sort_order", (row["id"],)
                ).fetchall()
            ]

    def get_active_items(self, library_id: str) -> List[str]:
        with self.database.read() as connection:
            return [row[0] for row in connection.execute(
                """SELECT item.content FROM library_items item
                   JOIN libraries lib ON lib.id = item.library_id
                   WHERE lib.id = ? AND lib.archived = 0 ORDER BY item.sort_order""",
                (library_id,),
            )]

    def replace_items(self, file_name: str, items: List[str]) -> None:
        with self.database.transaction() as connection:
            row = self._find_file(connection, file_name)
            if row is None:
                self._pending_items[file_name] = list(items)
                return
            self._replace_items(connection, str(row["id"]), items)

    def list_file_names(self) -> List[str]:
        with self.database.read() as connection:
            rows = connection.execute(
                "SELECT COALESCE(NULLIF(legacy_file_name, ''), name) FROM libraries WHERE archived = 0 ORDER BY 1"
            ).fetchall()
        return [row[0] for row in rows]

    def _updated_library(
        self, connection: sqlite3.Connection, library_id: str, missing: str = "词库不存在",
    ) -> Dict[str, Any]:
        row = connection.execute("SELECT * FROM libraries WHERE id = ?", (library_id,)).fetchone()
        if row is None:
            raise ValueError(missing)
        payload = self._row_payload(row)
        # Reject inconsistent historical aliases before committing any edits.
        self._find_file(connection, payload["file_name"])
        payload["archived"] = bool(row["archived"])
        payload["archived_at"] = row["archived_at"]
        payload["total_items"] = connection.execute(
            "SELECT COUNT(*) FROM library_items WHERE library_id = ?", (library_id,)
        ).fetchone()[0]
        return payload

    def update_metadata(
        self, library_id: str, name: str | None, library_type: str | None, updated_at: str,
    ) -> Dict[str, Any]:
        # Check active and archived aliases under the same write lock as the rename.
        # The old TXT and its provenance (legacy_file_name) remain unchanged.
        with self.database.transaction() as connection:
            if name and connection.execute(
                "SELECT 1 FROM libraries WHERE id <> ? AND (name = ? OR legacy_file_name = ?)",
                (library_id, name, name),
            ).fetchone():
                raise ValueError("词库名称或文件名已存在（含已归档词库）")
            changed = connection.execute(
                """UPDATE libraries SET name = COALESCE(?, name), library_type = ?, updated_at = ?
                   WHERE id = ? AND archived = 0""",
                (name, library_type, updated_at, library_id),
            )
            if not changed.rowcount:
                raise ValueError("词库不存在或已归档")
            return self._updated_library(connection, library_id)

    def set_enabled(self, library_id: str, enabled: bool, now: str) -> Dict[str, Any]:
        with self.database.transaction() as connection:
            changed = connection.execute(
                "UPDATE libraries SET enabled = ?, updated_at = ? WHERE id = ? AND archived = 0",
                (int(enabled), now, library_id),
            )
            if not changed.rowcount:
                raise ValueError("词库不存在")
            return self._updated_library(connection, library_id)

    def set_archived(self, library_id: str, archived: bool, now: str) -> Dict[str, Any]:
        with self.database.transaction() as connection:
            # Repeating the same request must preserve both timestamps and enabled state.
            connection.execute(
                """UPDATE libraries SET enabled = 0, archived = ?, archived_at = ?, updated_at = ?
                   WHERE id = ? AND archived <> ?""",
                (int(archived), now if archived else None, now, library_id, int(archived)),
            )
            return self._updated_library(
                connection, library_id, "词库不存在" if archived else "归档词库不存在"
            )

    def replace_library_items(self, library_id: str, items: List[str], now: str) -> Dict[str, Any]:
        with self.database.transaction() as connection:
            target = self._updated_library(connection, library_id)
            if target["archived"]:
                raise ValueError("归档词库需先取消归档，才能编辑词条")
            self._replace_items(connection, library_id, items)
            connection.execute("UPDATE libraries SET updated_at = ? WHERE id = ?", (now, library_id))
            return self._updated_library(connection, library_id)

    def get_merge_source(self, connection: sqlite3.Connection, library_id: str) -> Dict[str, Any]:
        row = connection.execute("SELECT * FROM libraries WHERE id = ?", (library_id,)).fetchone()
        if row is None:
            raise ValueError("所选词库不存在，请刷新后重新选择")
        payload = self._row_payload(row)
        payload["archived"] = bool(row["archived"])
        payload["items"] = [item["content"] for item in connection.execute(
            "SELECT content FROM library_items WHERE library_id = ? ORDER BY sort_order", (library_id,)
        )]
        return payload

    def library_name_exists(self, connection: sqlite3.Connection, name: str) -> bool:
        return connection.execute(
            "SELECT 1 FROM libraries WHERE name = ? OR legacy_file_name = ?", (name, name)
        ).fetchone() is not None

    def insert_library(self, connection: sqlite3.Connection, entry: Dict[str, Any]) -> None:
        # The caller holds the write lock. Never stage items by a potentially reused name.
        if self.library_name_exists(connection, entry["name"]):
            raise ValueError("词库名称或文件名已存在（含已归档词库）")
        self._upsert_library(connection, entry, False)
        self._replace_items(connection, entry["id"], entry["items"])

    def save_library_merge(
        self, connection: sqlite3.Connection, entry: Dict[str, Any], sources: List[Dict[str, Any]]
    ) -> None:
        """Use the caller's transaction; preserve every original item and unrelated library."""
        self.insert_library(connection, entry)
        for source in sources:
            if source["action"] == "keep":
                continue
            archived = source["action"] == "archive"
            connection.execute(
                """UPDATE libraries SET enabled = 0, archived = ?, archived_at = ?, updated_at = ?
                   WHERE id = ?""",
                (int(archived), entry["updated_at"] if archived else None,
                 entry["updated_at"], source["library_id"]),
            )


class SkillsRepository:
    def __init__(self, database: SQLiteDatabase):
        self.database = database

    def replace_index(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            files = [row for row in payload.get("files", []) if isinstance(row, dict) and row.get("file")]
            for position, row in enumerate(files):
                conn.execute(
                    """INSERT INTO skill_sections(source_file,module,section,title,enabled,sort_order,index_entry_json)
                       VALUES(?,?,?,?,?,?,?) ON CONFLICT(source_file) DO UPDATE SET module=excluded.module,
                       section=excluded.section,title=excluded.title,enabled=excluded.enabled,
                       sort_order=excluded.sort_order,index_entry_json=excluded.index_entry_json""",
                    (row["file"], row.get("module"), row.get("section"), row.get("title"), int(bool(row.get("enabled", True))), position, _dump(row)),
                )
        if connection is not None:
            operation(connection)
        else:
            with self.database.transaction() as conn:
                operation(conn)

    def read_index(self) -> Dict[str, Any]:
        with self.database.read() as connection:
            rows = connection.execute("SELECT index_entry_json FROM skill_sections ORDER BY sort_order, source_file").fetchall()
        return {"version": 1, "files": [_load(row["index_entry_json"], {}) for row in rows]}

    def replace_source(self, source_file: str, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            metadata = {key: value for key, value in payload.items() if key != "skills"}
            conn.execute(
                """INSERT INTO skill_sections(source_file,module,section,title,source_metadata_json)
                   VALUES(?,?,?,?,?) ON CONFLICT(source_file) DO UPDATE SET module=excluded.module,
                   section=excluded.section,title=excluded.title,source_metadata_json=excluded.source_metadata_json""",
                (source_file, payload.get("module"), payload.get("section"), payload.get("title"), _dump(metadata)),
            )
            conn.execute("DELETE FROM skills WHERE source_file = ?", (source_file,))
            for position, raw in enumerate(payload.get("skills", [])):
                if not isinstance(raw, dict):
                    continue
                item = dict(raw)
                skill_id = str(item.get("id") or _stable_key(source_file, item, position))
                question_types = list(item.pop("question_types", []) or [])
                tags = list(item.pop("tags", []) or [])
                known = {"id", "module", "section", "grade", "topic", "skill", "detail", "difficulty", "enabled", "sort_order"}
                extra = {key: value for key, value in item.items() if key not in known}
                sort_order = item.get("sort_order")
                if sort_order is None:
                    sort_order = position
                conn.execute(
                    """INSERT INTO skills(id,source_file,module,section,grade,topic,skill,detail,difficulty,enabled,sort_order,extra_json)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (skill_id, source_file, item.get("module") or payload.get("module"), item.get("section") or payload.get("section"),
                     item.get("grade"), item.get("topic"), item.get("skill"), item.get("detail"), item.get("difficulty"),
                     int(bool(item.get("enabled", True))), int(sort_order), _dump(extra)),
                )
                conn.executemany("INSERT INTO skill_question_types(skill_id,position,value) VALUES(?,?,?)", [(skill_id, i, str(value)) for i, value in enumerate(question_types)])
                conn.executemany("INSERT INTO skill_tags(skill_id,position,value) VALUES(?,?,?)", [(skill_id, i, str(value)) for i, value in enumerate(tags)])
        if connection is not None:
            operation(connection)
        else:
            with self.database.transaction() as conn:
                operation(conn)

    def read_source(self, source_file: str) -> Dict[str, Any]:
        with self.database.read() as connection:
            source = connection.execute("SELECT * FROM skill_sections WHERE source_file = ?", (source_file,)).fetchone()
            if source is None:
                return {"version": 1, "skills": []}
            payload = _load(source["source_metadata_json"], {"version": 1})
            skills = []
            for row in connection.execute("SELECT * FROM skills WHERE source_file = ? ORDER BY sort_order, id", (source_file,)).fetchall():
                item = _load(row["extra_json"], {})
                item.update({
                    "id": row["id"], "module": row["module"], "section": row["section"],
                    "grade": row["grade"], "topic": row["topic"], "skill": row["skill"],
                    "detail": row["detail"], "difficulty": row["difficulty"],
                    "enabled": bool(row["enabled"]), "sort_order": row["sort_order"],
                })
                item["question_types"] = [value["value"] for value in connection.execute("SELECT value FROM skill_question_types WHERE skill_id=? ORDER BY position", (row["id"],)).fetchall()]
                item["tags"] = [value["value"] for value in connection.execute("SELECT value FROM skill_tags WHERE skill_id=? ORDER BY position", (row["id"],)).fetchall()]
                skills.append(item)
            payload["skills"] = skills
            return payload


class ReportRepository:
    def __init__(self, database: SQLiteDatabase):
        self.database = database

    def replace_all(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            conn.execute("DELETE FROM practice_reports")
            for position, raw in enumerate(payload.get("reports", [])):
                if not isinstance(raw, dict):
                    continue
                item = dict(raw)
                self._insert(conn, item, position)
        if connection is not None:
            operation(connection)
        else:
            with self.database.transaction() as conn:
                operation(conn)

    def _insert(self, connection: sqlite3.Connection, item: Dict[str, Any], position: int) -> None:
        report_id = str(item.get("id") or _stable_key("report", item, position))
        connection.execute(
            """INSERT INTO practice_reports(id,position,created_at,report_date,module,module_label,total_count,correct_count,payload_json)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (report_id, position, item.get("created_at"), item.get("date"), item.get("module"), item.get("module_label"),
             int(item.get("total_count") or item.get("total_questions") or 0), int(item.get("correct_count") or item.get("correct") or 0), _dump(item)),
        )
        details = item.get("details")
        if isinstance(details, list):
            connection.executemany(
                "INSERT INTO practice_report_items(report_id,position,payload_json) VALUES(?,?,?)",
                [(report_id, i, _dump(value)) for i, value in enumerate(details)],
            )

    def append(self, item: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        if connection is None:
            with self.database.transaction() as conn:
                self.append(item, conn)
            return
        position = connection.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM practice_reports").fetchone()[0]
        self._insert(connection, item, position)

    def get(self, report_id: str, connection: sqlite3.Connection) -> Dict[str, Any] | None:
        row = connection.execute("SELECT payload_json FROM practice_reports WHERE id=?", (report_id,)).fetchone()
        return _load(row["payload_json"], None) if row else None

    def read_all(self) -> Dict[str, Any]:
        with self.database.read() as connection:
            # Read a consistent snapshot with two queries regardless of report count.
            connection.execute("BEGIN")
            by_report = {}
            for row in connection.execute("SELECT report_id, payload_json FROM practice_report_items ORDER BY report_id, position"):
                by_report.setdefault(row["report_id"], []).append(_load(row["payload_json"], {}))
            reports = []
            for row in connection.execute("SELECT id, payload_json FROM practice_reports ORDER BY position"):
                item = _load(row["payload_json"], {})
                if row["id"] in by_report:
                    item["details"] = by_report[row["id"]]
                reports.append(item)
        return {"version": 1, "reports": reports}


class GenerationJobRepository:
    """Transactional storage for cross-worker incremental generation jobs."""

    ACTIVE_STATUSES = {"queued", "generating"}

    def __init__(self, database: SQLiteDatabase):
        self.database = database

    @staticmethod
    def _payload(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "job_id": row["id"],
            "kind": row["kind"],
            "status": row["status"],
            "requested_count": int(row["requested_count"]),
            "generated_count": int(row["generated_count"]),
            "request": _load(row["request_json"], {}),
            "plan": _load(row["plan_json"], {}),
            "metadata": _load(row["metadata_json"], {}),
            "questions": _load(row["questions_json"], []),
            "error": row["error"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "expires_at": row["expires_at"],
        }

    def create(
        self,
        *,
        kind: str,
        requested_count: int,
        request: Dict[str, Any],
        plan: Dict[str, Any],
        metadata: Dict[str, Any],
        expires_at: str,
    ) -> Dict[str, Any]:
        job_id = uuid.uuid4().hex
        now = _now()
        with self.database.transaction() as connection:
            connection.execute(
                """INSERT INTO generation_jobs(
                       id,kind,status,requested_count,generated_count,request_json,plan_json,
                       metadata_json,questions_json,error,created_at,updated_at,expires_at
                   ) VALUES(?,?,'queued',?,0,?,?,?,'[]',NULL,?,?,?)""",
                (
                    job_id,
                    kind,
                    requested_count,
                    _dump(request),
                    _dump(plan),
                    _dump(metadata),
                    now,
                    now,
                    expires_at,
                ),
            )
        return self.get(job_id)

    def get(self, job_id: str, kind: str | None = None) -> Optional[Dict[str, Any]]:
        with self.database.read() as connection:
            if kind:
                row = connection.execute(
                    "SELECT * FROM generation_jobs WHERE id=? AND kind=?",
                    (job_id, kind),
                ).fetchone()
            else:
                row = connection.execute(
                    "SELECT * FROM generation_jobs WHERE id=?",
                    (job_id,),
                ).fetchone()
        return self._payload(row) if row else None

    def mark_generating(self, job_id: str) -> bool:
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "UPDATE generation_jobs SET status='generating',updated_at=? WHERE id=? AND status='queued'",
                (_now(), job_id),
            )
            if cursor.rowcount:
                return True
            row = connection.execute("SELECT status FROM generation_jobs WHERE id=?", (job_id,)).fetchone()
            return bool(row and row["status"] == "generating")

    def append_questions(self, job_id: str, questions: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not questions:
            return self.get(job_id)
        with self.database.transaction() as connection:
            row = connection.execute("SELECT * FROM generation_jobs WHERE id=?", (job_id,)).fetchone()
            if row is None:
                return None
            if row["status"] not in self.ACTIVE_STATUSES:
                return self._payload(row)
            existing = _load(row["questions_json"], [])
            remaining = max(0, int(row["requested_count"]) - len(existing))
            existing.extend(questions[:remaining])
            generated_count = len(existing)
            status = "completed" if generated_count >= int(row["requested_count"]) else "generating"
            connection.execute(
                """UPDATE generation_jobs
                   SET status=?,generated_count=?,questions_json=?,updated_at=? WHERE id=?""",
                (status, generated_count, _dump(existing), _now(), job_id),
            )
        return self.get(job_id)

    def fail(self, job_id: str, error: str) -> Optional[Dict[str, Any]]:
        with self.database.transaction() as connection:
            connection.execute(
                """UPDATE generation_jobs
                   SET status=CASE WHEN generated_count>0 THEN 'partial_failed' ELSE 'failed' END,
                       error=?,updated_at=?
                   WHERE id=? AND status IN ('queued','generating')""",
                (str(error)[:1000], _now(), job_id),
            )
        return self.get(job_id)

    def cancel(self, job_id: str, kind: str | None = None) -> Optional[Dict[str, Any]]:
        with self.database.transaction() as connection:
            if kind:
                connection.execute(
                    """UPDATE generation_jobs SET status='cancelled',updated_at=?
                       WHERE id=? AND kind=? AND status IN ('queued','generating')""",
                    (_now(), job_id, kind),
                )
            else:
                connection.execute(
                    """UPDATE generation_jobs SET status='cancelled',updated_at=?
                       WHERE id=? AND status IN ('queued','generating')""",
                    (_now(), job_id),
                )
        return self.get(job_id, kind)

    def cleanup_expired(self, before: str) -> int:
        with self.database.transaction() as connection:
            cursor = connection.execute("DELETE FROM generation_jobs WHERE expires_at<?", (before,))
            return int(cursor.rowcount or 0)


class ModelSettingsRepository:
    def __init__(self, database: SQLiteDatabase):
        self.database = database

    def read(self) -> Dict[str, Any]:
        with self.database.read() as connection:
            row = connection.execute("SELECT selected_model,updated_at FROM model_settings WHERE id=1").fetchone()
        return {"version": 1, "selected_model": row["selected_model"] if row else None, "updated_at": row["updated_at"] if row else None}

    def import_standalone_file(self, path: Path) -> None:
        """Legacy external model directories have a separate database."""
        if not path.is_file():
            return
        with self.database.transaction() as connection:
            if _has_user_data(connection):
                return
            self.write(_read_json(path, {}), connection)
            _record_source(connection, path)

    def write(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            conn.execute("INSERT INTO model_settings(id,selected_model,updated_at) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET selected_model=excluded.selected_model,updated_at=excluded.updated_at", (payload.get("selected_model"), payload.get("updated_at")))
        if connection is not None:
            operation(connection)
        else:
            with self.database.transaction() as conn:
                operation(conn)


class HomepageSettingsRepository:
    """Store the public homepage document in the generic app-state table."""

    STATE_KEY = "homepage_settings"

    def __init__(self, database: SQLiteDatabase):
        self.database = database

    def read(self) -> Dict[str, Any]:
        with self.database.read() as connection:
            row = connection.execute(
                "SELECT value FROM app_state WHERE key = ?",
                (self.STATE_KEY,),
            ).fetchone()
        return _load(row["value"], {}) if row else {}

    def write(self, payload: Dict[str, Any]) -> None:
        now = _now()
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO app_state(key, value, updated_at) VALUES(?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                """,
                (self.STATE_KEY, _dump(payload), now),
            )


class GalleryRepository:
    """Store Gallery metadata as one ordered document in app_state."""

    STATE_KEY = "gallery_items"

    def __init__(self, database: SQLiteDatabase):
        self.database = database

    def read(self) -> List[Dict[str, Any]]:
        with self.database.read() as connection:
            row = connection.execute(
                "SELECT value FROM app_state WHERE key = ?",
                (self.STATE_KEY,),
            ).fetchone()
        payload = _load(row["value"], []) if row else []
        return payload if isinstance(payload, list) else []

    def write(self, items: List[Dict[str, Any]]) -> None:
        now = _now()
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO app_state(key, value, updated_at) VALUES(?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                """,
                (self.STATE_KEY, _dump(items), now),
            )


class ReadingRepository:
    """Persistence for uploaded books, detected chapters, and guided reading reports."""

    def __init__(self, database: SQLiteDatabase):
        self.database = database

    @staticmethod
    def _chapter_payload(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "book_id": row["book_id"],
            "title": row["title"],
            "start_page": row["start_page"],
            "end_page": row["end_page"],
            "sort_order": row["sort_order"],
            "detection_source": row["detection_source"],
            "confidence": row["confidence"],
            "content_text": row["content_text"],
            "extra": _load(row["extra_json"], {}),
        }

    @staticmethod
    def _book_payload(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "description": row["description"],
            "age_level": row["age_level"],
            "language": row["language"],
            "pdf_asset": row["pdf_asset"],
            "cover_asset": row["cover_asset"],
            "pdf_sha256": row["pdf_sha256"],
            "page_count": row["page_count"],
            "status": row["status"],
            "extraction_status": row["extraction_status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "extra": _load(row["extra_json"], {}),
        }

    def create_book(self, book: Dict[str, Any], chapters: List[Dict[str, Any]]) -> Dict[str, Any]:
        with self.database.transaction() as connection:
            connection.execute(
                """INSERT INTO reading_books(
                       id,title,author,description,age_level,language,pdf_asset,cover_asset,
                       pdf_sha256,page_count,status,extraction_status,created_at,updated_at,extra_json
                   ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    book["id"], book["title"], book.get("author", ""),
                    book.get("description", ""), book.get("age_level", ""),
                    book.get("language", "English"), book["pdf_asset"],
                    book.get("cover_asset"), book["pdf_sha256"], int(book["page_count"]),
                    book.get("status", "draft"), book.get("extraction_status", "ready"),
                    book["created_at"], book["updated_at"], _dump(book.get("extra", {})),
                ),
            )
            self._replace_chapters(connection, book["id"], chapters)
        return self.get_book(book["id"])  # type: ignore[return-value]

    def _replace_chapters(
        self, connection: sqlite3.Connection, book_id: str, chapters: List[Dict[str, Any]]
    ) -> None:
        connection.execute("DELETE FROM reading_chapters WHERE book_id=?", (book_id,))
        for position, chapter in enumerate(chapters):
            connection.execute(
                """INSERT INTO reading_chapters(
                       id,book_id,title,start_page,end_page,sort_order,detection_source,
                       confidence,content_text,extra_json
                   ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    chapter.get("id") or uuid.uuid4().hex, book_id, chapter["title"],
                    int(chapter["start_page"]), int(chapter["end_page"]),
                    int(chapter.get("sort_order", position)),
                    chapter.get("detection_source", "admin"),
                    float(chapter.get("confidence", 1.0)), chapter.get("content_text", ""),
                    _dump(chapter.get("extra", {})),
                ),
            )

    def replace_chapters(self, book_id: str, chapters: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        with self.database.transaction() as connection:
            if not connection.execute("SELECT 1 FROM reading_books WHERE id=?", (book_id,)).fetchone():
                return None
            self._replace_chapters(connection, book_id, chapters)
            connection.execute(
                "UPDATE reading_books SET updated_at=?,extraction_status='ready' WHERE id=?",
                (_now(), book_id),
            )
        return self.get_book(book_id)

    def get_book(self, book_id: str) -> Optional[Dict[str, Any]]:
        with self.database.read() as connection:
            row = connection.execute("SELECT * FROM reading_books WHERE id=?", (book_id,)).fetchone()
            if row is None:
                return None
            payload = self._book_payload(row)
            chapters = connection.execute(
                "SELECT * FROM reading_chapters WHERE book_id=? ORDER BY sort_order,id", (book_id,)
            ).fetchall()
        payload["chapters"] = [self._chapter_payload(chapter) for chapter in chapters]
        return payload

    def find_book_by_sha256(self, digest: str) -> Optional[Dict[str, Any]]:
        with self.database.read() as connection:
            row = connection.execute("SELECT id FROM reading_books WHERE pdf_sha256=?", (digest,)).fetchone()
        return self.get_book(row["id"]) if row else None

    def list_books(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        query = "SELECT * FROM reading_books"
        parameters: List[Any] = []
        if status:
            query += " WHERE status=?"
            parameters.append(status)
        query += " ORDER BY updated_at DESC,title"
        with self.database.read() as connection:
            rows = connection.execute(query, parameters).fetchall()
            if not rows:
                return []
            ids = [row["id"] for row in rows]
            placeholders = ",".join("?" for _ in ids)
            chapter_rows = connection.execute(
                f"SELECT * FROM reading_chapters WHERE book_id IN ({placeholders}) ORDER BY book_id,sort_order,id",
                ids,
            ).fetchall()
        chapters_by_book: Dict[str, List[Dict[str, Any]]] = {book_id: [] for book_id in ids}
        for chapter in chapter_rows:
            chapters_by_book[chapter["book_id"]].append(self._chapter_payload(chapter))
        books = []
        for row in rows:
            payload = self._book_payload(row)
            payload["chapters"] = chapters_by_book[row["id"]]
            books.append(payload)
        return books

    def update_book(self, book_id: str, values: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {"title", "author", "description", "age_level", "language", "status", "extraction_status", "cover_asset"}
        updates = {key: value for key, value in values.items() if key in allowed}
        if not updates:
            return self.get_book(book_id)
        updates["updated_at"] = _now()
        assignments = ",".join(f"{key}=?" for key in updates)
        with self.database.transaction() as connection:
            cursor = connection.execute(
                f"UPDATE reading_books SET {assignments} WHERE id=?",
                [*updates.values(), book_id],
            )
            if not cursor.rowcount:
                return None
        return self.get_book(book_id)

    @staticmethod
    def _question_payload(row: sqlite3.Row, include_private: bool) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "id": row["id"], "position": row["position"],
            "question_text": row["question_text"], "question_type": row["question_type"],
            "purpose": row["purpose"], "child_answer": row["child_answer"],
            "input_mode": row["input_mode"], "feedback": row["feedback"],
            "understanding_level": row["understanding_level"],
            "follow_up_question": row["follow_up_question"],
            "follow_up_answer": row["follow_up_answer"],
            "follow_up_feedback": row["follow_up_feedback"], "answered_at": row["answered_at"],
        }
        translation = _load(row["extra_json"], {}).get("question_text_en")
        if translation:
            payload["question_text_en"] = translation
        category = _load(row["extra_json"], {}).get("reading_category")
        if category:
            payload["reading_category"] = category
        if include_private:
            payload.update({
                "reference_answer": row["reference_answer"],
                "evidence": _load(row["evidence_json"], []),
                "parent_note": row["parent_note"],
            })
        return payload

    @classmethod
    def _session_payload(cls, row: sqlite3.Row, questions: List[sqlite3.Row], include_private: bool) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "id": row["id"], "book_id": row["book_id"],
            "chapter_ids": _load(row["chapter_ids_json"], []), "status": row["status"],
            "question_count": row["question_count"], "question_focus": row["question_focus"],
            "overall_level": row["overall_level"],
            "student_summary": row["student_summary"], "created_at": row["created_at"],
            "updated_at": row["updated_at"], "completed_at": row["completed_at"],
            "questions": [cls._question_payload(question, include_private) for question in questions],
            "preparation": _load(row["preparation_json"], {}),
        }
        if payload["preparation"] and not include_private:
            evaluation = _load(row["evaluation_json"], {})
            payload["evaluation"] = {key: evaluation.get(key, []) for key in ("strengths", "review_next", "next_steps")}
        if include_private:
            payload["parent_summary"] = row["parent_summary"]
            payload["evaluation"] = _load(row["evaluation_json"], {})
        return payload

    def create_session(self, session: Dict[str, Any], questions: List[Dict[str, Any]]) -> Dict[str, Any]:
        with self.database.transaction() as connection:
            connection.execute(
                """INSERT INTO reading_sessions(
                       id,access_token_hash,book_id,chapter_ids_json,status,question_count,question_focus,
                       created_at,updated_at,evaluation_json,preparation_json
                   ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    session["id"], session["access_token_hash"], session["book_id"],
                    _dump(session["chapter_ids"]), "active", len(questions),
                    session.get("question_focus", "mixed"),
                    session["created_at"], session["updated_at"], "{}", _dump(session.get("preparation", {})),
                ),
            )
            for position, question in enumerate(questions):
                connection.execute(
                    """INSERT INTO reading_session_questions(
                           id,session_id,position,question_text,question_type,purpose,
                           reference_answer,evidence_json,extra_json
                       ) VALUES(?,?,?,?,?,?,?,?,?)""",
                    (
                        question.get("id") or uuid.uuid4().hex, session["id"], position,
                        question["question_text"], question.get("question_type", "understanding"),
                        question.get("purpose", ""), question.get("reference_answer", ""),
                        _dump(question.get("evidence", [])), _dump(question.get("extra", {})),
                    ),
                )
        return self.get_session(session["id"], include_private=True)  # type: ignore[return-value]

    def get_session(self, session_id: str, include_private: bool = False) -> Optional[Dict[str, Any]]:
        with self.database.read() as connection:
            row = connection.execute("SELECT * FROM reading_sessions WHERE id=?", (session_id,)).fetchone()
            if row is None:
                return None
            questions = connection.execute(
                "SELECT * FROM reading_session_questions WHERE session_id=? ORDER BY position,id",
                (session_id,),
            ).fetchall()
        return self._session_payload(row, questions, include_private)

    def save_preparation(self, session_id, preparation, expected_revision, results=None, evaluation=None):
        """Compare-and-swap protects drafts and makes batch submission atomic."""
        with self.database.transaction() as connection:
            row = connection.execute("SELECT preparation_json,status FROM reading_sessions WHERE id=?", (session_id,)).fetchone()
            current = _load(row["preparation_json"], {}) if row else {}
            if not row or row["status"] != "active" or current.get("revision") != expected_revision:
                raise ValueError("草稿已在其他窗口更新或已提交，请重新打开课程后重试")
            preparation = dict(preparation, revision=expected_revision + 1)
            connection.execute("UPDATE reading_sessions SET preparation_json=?,updated_at=? WHERE id=?",
                               (_dump(preparation), _now(), session_id))
            if results is not None:
                for question in results:
                    connection.execute("""UPDATE reading_session_questions SET child_answer=?,input_mode='text',
                        feedback=?,understanding_level=?,parent_note=?,answered_at=? WHERE id=? AND session_id=?""",
                        (question["child_answer"], question["feedback"], question["understanding_level"],
                         question["parent_note"], _now(), question["id"], session_id))
            if evaluation is not None:
                connection.execute("""UPDATE reading_sessions SET status='completed',overall_level=?,student_summary=?,
                    parent_summary=?,evaluation_json=?,completed_at=? WHERE id=?""",
                    (evaluation["overall_level"], evaluation["student_summary"], evaluation["parent_summary"],
                     _dump(evaluation), _now(), session_id))
        return self.get_session(session_id, include_private=True)

    def backfill_preparation_references(self, session_id, answers):
        """Fill only missing legacy rubrics; retain every existing answer and grade."""
        placeholder = 'Use the lesson text and teacher notes as context; accept supported alternative interpretations.'
        with self.database.transaction() as connection:
            for question_id, answer in answers.items():
                connection.execute("""UPDATE reading_session_questions SET reference_answer=?
                    WHERE session_id=? AND id=? AND reference_answer IN ('', ?)""",
                    (answer, session_id, question_id, placeholder))
        return self.get_session(session_id, include_private=True)

    def get_session_token_hash(self, session_id: str) -> Optional[str]:
        with self.database.read() as connection:
            row = connection.execute(
                "SELECT access_token_hash FROM reading_sessions WHERE id=?", (session_id,)
            ).fetchone()
        return row["access_token_hash"] if row else None

    def list_sessions(self) -> List[Dict[str, Any]]:
        with self.database.read() as connection:
            rows = connection.execute("SELECT * FROM reading_sessions ORDER BY created_at DESC").fetchall()
            if not rows:
                return []
            ids = [row["id"] for row in rows]
            placeholders = ",".join("?" for _ in ids)
            question_rows = connection.execute(
                f"SELECT * FROM reading_session_questions WHERE session_id IN ({placeholders}) ORDER BY session_id,position,id",
                ids,
            ).fetchall()
        questions_by_session: Dict[str, List[sqlite3.Row]] = {session_id: [] for session_id in ids}
        for question in question_rows:
            questions_by_session[question["session_id"]].append(question)
        return [
            self._session_payload(row, questions_by_session[row["id"]], include_private=True)
            for row in rows
        ]

    def update_question(self, session_id: str, question_id: str, values: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {
            "child_answer", "input_mode", "feedback", "understanding_level", "parent_note",
            "follow_up_question", "follow_up_answer", "follow_up_feedback", "answered_at",
        }
        updates = {key: value for key, value in values.items() if key in allowed}
        if not updates:
            return self.get_session(session_id, include_private=True)
        with self.database.transaction() as connection:
            cursor = connection.execute(
                f"UPDATE reading_session_questions SET {','.join(f'{key}=?' for key in updates)} WHERE id=? AND session_id=?",
                [*updates.values(), question_id, session_id],
            )
            if not cursor.rowcount:
                return None
            connection.execute("UPDATE reading_sessions SET updated_at=? WHERE id=?", (_now(), session_id))
        return self.get_session(session_id, include_private=True)

    def complete_session(self, session_id: str, evaluation: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        now = _now()
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """UPDATE reading_sessions SET status='completed',overall_level=?,student_summary=?,
                       parent_summary=?,evaluation_json=?,updated_at=?,completed_at=? WHERE id=?""",
                (
                    evaluation.get("overall_level"), evaluation.get("student_summary", ""),
                    evaluation.get("parent_summary", ""), _dump(evaluation), now, now, session_id,
                ),
            )
            if not cursor.rowcount:
                return None
        return self.get_session(session_id, include_private=True)


class TodoRepository:
    def __init__(self, database: SQLiteDatabase):
        self.database = database

    _INSERT_SCHEDULE_EVENT = """INSERT INTO todo_family_schedule(
        id, title, event_date, start_time, location, label, end_time,
        repeat, repeat_weekdays, end_date, repeat_month_day
    ) VALUES(
        :id, :title, :event_date, :start_time, :location, :label, :end_time,
        :repeat, :repeat_weekdays, :end_date, :repeat_month_day
    )"""

    def schedule_events(self, start: str = "0001-01-01", end: str = "9999-12-31") -> list[dict]:
        with self.database.read() as connection:
            rows = connection.execute(
                """SELECT id, title, event_date, start_time, location, label, end_time,
                          repeat, repeat_weekdays, end_date, repeat_month_day
                   FROM todo_family_schedule
                   WHERE event_date <= ? AND (
                       event_date >= ? OR (repeat != 'once' AND (end_date IS NULL OR end_date >= ?))
                   )
                   ORDER BY event_date, start_time, title, id""",
                (end, start, start),
            ).fetchall()
        events = []
        for row in rows:
            event = dict(row)
            event["repeat_weekdays"] = _load(event["repeat_weekdays"], [])
            event["repeat_month_day"] = _load(event["repeat_month_day"], None)
            events.append(event)
        return events

    @staticmethod
    def _schedule_event_parameters(event: dict) -> dict:
        return {
            **event,
            "repeat_weekdays": _dump(event["repeat_weekdays"]),
            "repeat_month_day": _dump(event["repeat_month_day"]) if event["repeat_month_day"] is not None else None,
        }

    def schedule_labels(self) -> list[str]:
        with self.database.read() as connection:
            return [
                row["label"] for row in connection.execute(
                    "SELECT label FROM todo_family_schedule_labels ORDER BY used_order DESC, label"
                )
            ]

    def save_schedule_event(self, event: dict, *, create: bool) -> bool:
        parameters = self._schedule_event_parameters(event)
        with self.database.transaction() as connection:
            if create:
                connection.execute(self._INSERT_SCHEDULE_EVENT, parameters)
            else:
                updated = connection.execute(
                    """UPDATE todo_family_schedule
                       SET title=:title, event_date=:event_date, start_time=:start_time,
                           location=:location, label=:label, end_time=:end_time, repeat=:repeat,
                           repeat_weekdays=:repeat_weekdays, end_date=:end_date, repeat_month_day=:repeat_month_day
                       WHERE id=:id""",
                    parameters,
                )
                if not updated.rowcount:
                    return False
            connection.execute(
                """INSERT INTO todo_family_schedule_labels(label, used_order)
                   VALUES (?, (SELECT COALESCE(MAX(used_order), 0) + 1 FROM todo_family_schedule_labels))
                   ON CONFLICT(label) DO UPDATE SET used_order=excluded.used_order""",
                (event["label"],),
            )
            return True

    def delete_schedule_event(self, event_id: str) -> bool:
        with self.database.transaction() as connection:
            cursor = connection.execute("DELETE FROM todo_family_schedule WHERE id=?", (event_id,))
            return bool(cursor.rowcount)

    def restore_schedule_events(self, events: list[dict], labels: list[str] | None) -> None:
        with self.database.transaction() as connection:
            connection.execute("DELETE FROM todo_family_schedule")
            connection.executemany(
                self._INSERT_SCHEDULE_EVENT,
                [self._schedule_event_parameters(event) for event in events],
            )
            if labels is not None:
                connection.execute("DELETE FROM todo_family_schedule_labels")
                connection.executemany(
                    "INSERT INTO todo_family_schedule_labels(label, used_order) VALUES(?, ?)",
                    [(label, order) for order, label in enumerate(reversed(labels), 1)],
                )
            connection.execute(
                """INSERT OR IGNORE INTO todo_family_schedule_labels(label, used_order)
                   SELECT DISTINCT label, 0 FROM todo_family_schedule"""
            )

    def schedule_share_digest(self) -> str:
        with self.database.read() as connection:
            row = connection.execute("SELECT value FROM app_state WHERE key='todo_family_schedule_share'").fetchone()
        return row["value"] if row else ""

    def set_schedule_share_digest(self, digest: str) -> None:
        with self.database.transaction() as connection:
            if digest:
                connection.execute(
                    """INSERT INTO app_state(key,value,updated_at) VALUES('todo_family_schedule_share',?,?)
                       ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
                    (digest, _now()),
                )
            else:
                connection.execute("DELETE FROM app_state WHERE key='todo_family_schedule_share'")

    def read_settings(self) -> Dict[str, Any]:
        with self.database.read() as connection:
            row = connection.execute("SELECT * FROM todo_settings WHERE id=1").fetchone()
        if row is None:
            return {}
        payload = _load(row["extra_json"], {})
        payload.update({"version": 1, "timezone": row["timezone"], "recurrence_horizon_days": row["recurrence_horizon_days"], "backup_retention": row["backup_retention"], "updated_at": row["updated_at"]})
        return payload

    def write_settings(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        known = {"version", "timezone", "recurrence_horizon_days", "backup_retention", "updated_at"}
        extra = {key: value for key, value in payload.items() if key not in known}
        def operation(conn: sqlite3.Connection) -> None:
            conn.execute("""INSERT INTO todo_settings(id,timezone,recurrence_horizon_days,backup_retention,updated_at,extra_json)
                VALUES(1,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET timezone=excluded.timezone,
                recurrence_horizon_days=excluded.recurrence_horizon_days,backup_retention=excluded.backup_retention,
                updated_at=excluded.updated_at,extra_json=excluded.extra_json""",
                (payload.get("timezone", "Asia/Shanghai"), int(payload.get("recurrence_horizon_days", 400)), int(payload.get("backup_retention", 50)), payload.get("updated_at"), _dump(extra)))
        if connection is not None: operation(connection)
        else:
            with self.database.transaction() as conn: operation(conn)

    def replace_subjects(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            rows = [row for row in payload.get("subjects", []) if isinstance(row, dict) and row.get("id")]
            for position, row in enumerate(rows):
                conn.execute(
                    """INSERT INTO todo_subjects(id,name,color,sort_order,enabled,payload_json)
                       VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,
                       color=excluded.color,sort_order=excluded.sort_order,enabled=excluded.enabled,
                       payload_json=excluded.payload_json""",
                    (row["id"], row.get("name", ""), row.get("color", "#6B7280"), int(row.get("sort_order", position)), int(bool(row.get("enabled", True))), _dump(row)),
                )
            ids = [str(row["id"]) for row in rows]
            exclusion = ""
            parameters: list[Any] = []
            if ids:
                exclusion = f"id NOT IN ({','.join('?' for _ in ids)}) AND "
                parameters.extend(ids)
            conn.execute(
                f"""DELETE FROM todo_subjects
                    WHERE {exclusion}
                    NOT EXISTS(SELECT 1 FROM todo_templates WHERE todo_templates.subject_id=todo_subjects.id)
                    AND NOT EXISTS(SELECT 1 FROM todo_tasks WHERE todo_tasks.subject_id=todo_subjects.id)""",
                parameters,
            )
        if connection is not None: operation(connection)
        else:
            with self.database.transaction() as conn: operation(conn)

    def read_subjects(self) -> Dict[str, Any]:
        with self.database.read() as connection:
            rows = connection.execute("SELECT payload_json FROM todo_subjects ORDER BY sort_order,id").fetchall()
        return {"version": 1, "subjects": [_load(row["payload_json"], {}) for row in rows]}

    def replace_templates(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            rows = [row for row in payload.get("templates", []) if isinstance(row, dict) and row.get("id")]
            for row in rows:
                if not isinstance(row, dict) or not row.get("id"): continue
                weekdays = list(row.get("repeat_weekdays", []) or [])
                stored = dict(row); stored.pop("repeat_weekdays", None)
                conn.execute(
                    """INSERT INTO todo_templates(id,subject_id,title,start_date,end_date,repeat_kind,active,payload_json)
                       VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET subject_id=excluded.subject_id,
                       title=excluded.title,start_date=excluded.start_date,end_date=excluded.end_date,
                       repeat_kind=excluded.repeat_kind,active=excluded.active,payload_json=excluded.payload_json""",
                    (row["id"], row.get("subject_id"), row.get("title", ""), row.get("start_date"), row.get("end_date"), row.get("repeat", "once"), int(bool(row.get("active", True))), _dump(stored)),
                )
                conn.execute("DELETE FROM todo_template_weekdays WHERE template_id=?", (row["id"],))
                conn.executemany("INSERT INTO todo_template_weekdays(template_id,position,weekday) VALUES(?,?,?)", [(row["id"], i, int(value)) for i, value in enumerate(weekdays)])
            ids = [str(row["id"]) for row in rows]
            if ids:
                placeholders = ",".join("?" for _ in ids)
                conn.execute(
                    f"""DELETE FROM todo_templates WHERE id NOT IN ({placeholders})
                        AND NOT EXISTS(SELECT 1 FROM todo_tasks WHERE todo_tasks.template_id=todo_templates.id)""",
                    ids,
                )
            else:
                conn.execute(
                    "DELETE FROM todo_templates WHERE NOT EXISTS(SELECT 1 FROM todo_tasks WHERE todo_tasks.template_id=todo_templates.id)"
                )
        if connection is not None: operation(connection)
        else:
            with self.database.transaction() as conn: operation(conn)

    def read_templates(self) -> Dict[str, Any]:
        with self.database.read() as connection:
            weekdays: dict[str, list[int]] = {}
            for row in connection.execute("SELECT template_id,weekday FROM todo_template_weekdays ORDER BY template_id,position"):
                weekdays.setdefault(row["template_id"], []).append(row["weekday"])
            result = []
            for row in connection.execute("SELECT id,payload_json FROM todo_templates ORDER BY start_date,id"):
                item = _load(row["payload_json"], {})
                item["repeat_weekdays"] = weekdays.get(row["id"], [])
                result.append(item)
        return {"version": 1, "templates": result}

    @staticmethod
    def _insert_task_event(conn: sqlite3.Connection, task_id: str, position: int, event: dict) -> None:
        details = {key: value for key, value in event.items() if key not in {"type", "at"}}
        conn.execute(
            "INSERT INTO todo_task_history(task_id,position,event_type,event_at,details_json) VALUES(?,?,?,?,?)",
            (task_id, position, event.get("type", "unknown"), event.get("at"), _dump(details)),
        )

    def update_task_progress(self, task: dict, previous_history_size: int) -> None:
        """Completion and reward changes keep the calendar position and prior events intact."""
        stored = dict(task)
        history = stored.pop("history")
        with self.database.transaction() as conn:
            cursor = conn.execute(
                "UPDATE todo_tasks SET completed_at=?,payload_json=? WHERE id=?",
                (task.get("completed_at"), _dump(stored), task["id"]),
            )
            if cursor.rowcount != 1:
                raise ValueError("Missing Todo task")
            for position in range(previous_history_size, len(history)):
                self._insert_task_event(conn, task["id"], position, history[position])

    def replace_tasks(self, month: str, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            conn.execute("DELETE FROM todo_tasks WHERE substr(planned_date,1,7)=?", (month,))
            for position, row in enumerate(payload.get("tasks", [])):
                if not isinstance(row, dict) or not row.get("id"): continue
                history = list(row.get("history", []) or [])
                stored = dict(row); stored.pop("history", None)
                conn.execute("INSERT INTO todo_tasks(id,position,subject_id,template_id,title,planned_date,lifecycle_status,completed_at,payload_json) VALUES(?,?,?,?,?,?,?,?,?)", (row["id"], position, row.get("subject_id"), row.get("template_id"), row.get("title", ""), row.get("planned_date"), row.get("lifecycle_status", "active"), row.get("completed_at"), _dump(stored)))
                for history_position, event in enumerate(history):
                    self._insert_task_event(conn, row["id"], history_position, event)
        if connection is not None: operation(connection)
        else:
            with self.database.transaction() as conn: operation(conn)

    def task_rows(
        self, *, month: str | None = None, task_id: str | None = None, include_history: bool = True,
    ) -> list[dict]:
        where, params = "", ()
        if task_id is not None:
            where, params = "WHERE t.id=?", (task_id,)
        elif month is not None:
            where, params = "WHERE t.planned_date BETWEEN ? AND ?", (month + "-01", month + "-31")
        with self.database.read() as conn:
            if not include_history:
                return [_load(row[0], {}) for row in conn.execute(
                    f"SELECT t.payload_json FROM todo_tasks t {where}", params
                )]
            # Keep the legacy month/position order for exports and read events in one pass.
            tasks = {}
            for row in conn.execute(
                f"""SELECT t.id,t.payload_json FROM todo_tasks t {where}
                    ORDER BY substr(t.planned_date,1,7),t.position,t.id""", params
            ):
                item = _load(row["payload_json"], {})
                item["history"] = []
                tasks[row["id"]] = item
            for event in conn.execute(
                f"""SELECT h.* FROM todo_task_history h JOIN todo_tasks t ON t.id=h.task_id
                    {where} ORDER BY h.task_id,h.position""", params
            ):
                tasks[event["task_id"]]["history"].append({
                    "type": event["event_type"], "at": event["event_at"], **_load(event["details_json"], {}),
                })
            return list(tasks.values())

    def read_tasks(self, month: str) -> Dict[str, Any]:
        return {"version": 1, "month": month, "tasks": self.task_rows(month=month)}

    def list_months(self) -> List[str]:
        with self.database.read() as connection:
            rows = connection.execute("SELECT DISTINCT substr(planned_date,1,7) AS month FROM todo_tasks WHERE planned_date IS NOT NULL ORDER BY month").fetchall()
        return [row["month"] for row in rows if row["month"]]

    def delete_all_tasks(self, connection: sqlite3.Connection | None = None) -> None:
        if connection is not None: connection.execute("DELETE FROM todo_tasks")
        else:
            with self.database.transaction() as conn: conn.execute("DELETE FROM todo_tasks")

    def _replace_payload_rows(self, table: str, list_name: str, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        def operation(conn: sqlite3.Connection) -> None:
            conn.execute(f"DELETE FROM {table}")
            for position, row in enumerate(payload.get(list_name, [])):
                if not isinstance(row, dict): continue
                key = str(row.get("id") or _stable_key(table, row, position))
                if table == "todo_reports":
                    conn.execute("INSERT INTO todo_reports(record_key,position,payload_json) VALUES(?,?,?)", (key, position, _dump(row)))
                else:
                    conn.execute("INSERT INTO points_ledger(record_key,position,transaction_type,points,purpose,created_at,payload_json) VALUES(?,?,?,?,?,?,?)", (key, position, row.get("type", "spend"), int(row.get("points", 0)), str(row.get("purpose", "")), row.get("created_at"), _dump(row)))
        if connection is not None: operation(connection)
        else:
            with self.database.transaction() as conn: operation(conn)

    def replace_reports(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        self._replace_payload_rows("todo_reports", "reports", payload, connection)

    def replace_ledger(self, payload: Dict[str, Any], connection: sqlite3.Connection | None = None) -> None:
        self._replace_payload_rows("points_ledger", "transactions", payload, connection)

    def _read_payload_rows(self, table: str, list_name: str) -> Dict[str, Any]:
        with self.database.read() as connection:
            rows = connection.execute(f"SELECT payload_json FROM {table} ORDER BY position").fetchall()
        return {"version": 1, list_name: [_load(row["payload_json"], {}) for row in rows]}

    def read_reports(self) -> Dict[str, Any]: return self._read_payload_rows("todo_reports", "reports")
    def read_ledger(self) -> Dict[str, Any]: return self._read_payload_rows("points_ledger", "transactions")


def _read_json(path: Path, fallback: Dict[str, Any]) -> Dict[str, Any]:
    if not path.is_file(): return dict(fallback)
    with path.open("r", encoding="utf-8") as handle: payload = json.load(handle)
    if not isinstance(payload, dict): raise ValueError(f"JSON 顶层必须是对象: {path}")
    return payload


def _record_source(connection: sqlite3.Connection, path: Path) -> None:
    if not path.is_file(): return
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    connection.execute("INSERT OR IGNORE INTO data_migration_sources(source_path,sha256,imported_at) VALUES(?,?,?)", (str(path.resolve()), digest, _now()))


def _parse_legacy_items(path: Path, subject: str) -> List[str]:
    if not path.is_file(): return []
    content = path.read_text(encoding="utf-8").strip()
    if not content: return []
    separator = r"[,，\r\n]+" if subject == "chinese" else r"[,\r\n]+"
    return [item.strip() for item in re.split(separator, content) if item.strip()]


# The path in the original marker is audit information, not a database identity.
# Continue writing the historical format so that older tools recognize a fresh import.
_MAIN_MARKER = "legacy_migrated:"
_TODO_MARKER = "todo_legacy_migrated:"
_MAIN_TARGETS = (
    "libraries", "library_items", "skill_sections", "skills", "skill_question_types",
    "skill_tags", "practice_reports", "practice_report_items", "model_settings",
)
_TODO_TARGETS = (
    "todo_settings", "todo_subjects", "todo_templates", "todo_template_weekdays",
    "todo_tasks", "todo_task_history", "todo_reports", "points_ledger",
    "todo_family_schedule", "todo_family_schedule_labels",
)


def _migration_markers(connection: sqlite3.Connection) -> dict[str, str]:
    # GLOB treats the underscores in these prefixes literally, unlike LIKE.
    return {row[0]: row[1] for row in connection.execute(
        "SELECT key,value FROM app_state WHERE key GLOB ? OR key GLOB ?",
        (_MAIN_MARKER + "*", _TODO_MARKER + "*"),
    )}


def _has_rows(connection: sqlite3.Connection, tables: Iterable[str]) -> bool:
    for table in tables:
        quoted = table.replace('"', '""')
        if connection.execute(f'SELECT 1 FROM "{quoted}" LIMIT 1').fetchone():
            return True
    return False


def _has_user_data(connection: sqlite3.Connection) -> bool:
    # Include app_state, migration receipts and previously issued row IDs. A database
    # with records outside legacy import targets is not an empty installation.
    tables = (row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND (name NOT GLOB 'sqlite_*' OR name = 'sqlite_sequence') AND name <> 'schema_migrations'"
    ))
    return _has_rows(connection, tables)


def _valid_markers(markers: dict[str, str]) -> bool:
    return all(value == "1" and key not in (_MAIN_MARKER, _TODO_MARKER)
               for key, value in markers.items())


def _import_status(
    connection: sqlite3.Connection, markers: dict[str, str], prefix: str, other_key: str,
) -> str:
    if not markers:
        return "protected_existing_data" if _has_user_data(connection) else "pending"
    if not _valid_markers(markers):
        return "protected_existing_data"
    if any(key.startswith(prefix) for key in markers):
        return "already_migrated"

    # Older versions committed the main and Todo imports separately. Only resume
    # the missing part in the original location and with empty destination tables.
    if markers != {other_key: "1"}:
        return "protected_relocated"

    # A lost marker must not resurrect records deliberately cleared after import.
    # Only receipts belonging to the already completed scope are expected here.
    completed_root = Path(other_key.split(":", 1)[1])
    for row in connection.execute("SELECT source_path FROM data_migration_sources"):
        source = Path(row[0])
        if not source.is_relative_to(completed_root):
            return "protected_existing_data"
        if prefix == _TODO_MARKER and source.parent not in (completed_root, completed_root / "skills"):
            return "protected_existing_data"

    tables = _TODO_TARGETS if prefix == _TODO_MARKER else _MAIN_TARGETS
    return "protected_existing_data" if _has_rows(connection, tables) else "pending"


def _import_todo(root: Path, db: SQLiteDatabase, connection: sqlite3.Connection) -> None:
    repository = TodoRepository(db)
    settings = _read_json(root / "settings.json", {})
    if settings: repository.write_settings(settings, connection)
    subjects = _read_json(root / "subjects.json", {"subjects": []})
    if subjects.get("subjects"): repository.replace_subjects(subjects, connection)
    templates = _read_json(root / "templates.json", {"templates": []})
    if templates.get("templates"): repository.replace_templates(templates, connection)
    repository.replace_reports(_read_json(root / "reports.json", {"reports": []}), connection)
    repository.replace_ledger(_read_json(root / "points-ledger.json", {"transactions": []}), connection)
    task_files = sorted((root / "tasks").glob("*.json"))
    for path in task_files:
        repository.replace_tasks(path.stem, _read_json(path, {"tasks": []}), connection)
    sources = [root / name for name in ("settings.json", "subjects.json", "templates.json",
                                         "reports.json", "points-ledger.json")]
    for path in sources + task_files:
        _record_source(connection, path)


def _import_main(root: Path, db: SQLiteDatabase, connection: sqlite3.Connection) -> None:
    library_repository = LibraryRepository(db)
    skills_repository = SkillsRepository(db)
    report_repository = ReportRepository(db)
    model_repository = ModelSettingsRepository(db)
    registry_path = root / "library_registry.json"
    archive_path = root / "library_archive.json"
    registry = _read_json(registry_path, {"version": 1, "libraries": []})
    archive = _read_json(archive_path, {"version": 1, "libraries": []})
    active_rows = [dict(row) for row in registry.get("libraries", []) if isinstance(row, dict)]
    archived_rows = [dict(row) for row in archive.get("libraries", []) if isinstance(row, dict)]
    known_names = {str(row.get("file_name") or row.get("name")) for row in [*active_rows, *archived_rows]}
    for path in sorted(root.glob("*.txt")):
        if path.stem in known_names: continue
        subject = "chinese" if path.stem.startswith("chinese_") else "english"
        now = _now()
        active_rows.append({"id": uuid.uuid5(uuid.NAMESPACE_URL, f"jingsen-library:{path.stem}").hex, "subject": subject, "name": path.stem, "file_name": path.stem, "enabled": True, "created_at": now, "updated_at": now})

    # An interrupted legacy archive can leave the same ID in both files. Keep
    # both filenames reserved above, but only the archive may supply its items.
    archived_ids = {str(row["id"]) for row in archived_rows}
    active_rows = [row for row in active_rows if str(row["id"]) not in archived_ids]

    # Preserve the type inference formerly performed on every service construction.
    for entry in active_rows + archived_rows:
        name = str(entry.get("name") or entry.get("file_name") or "")
        if entry.get("subject") == "chinese" and not entry.get("library_type"):
            entry["library_type"] = infer_chinese_library_type(name)

    library_repository.replace_registry({"version": 1, "libraries": active_rows}, connection)
    library_repository.replace_archive({"version": 1, "libraries": archived_rows}, connection)
    # replace_archive already persisted embedded lists, including explicitly empty lists.
    from_files = active_rows + [row for row in archived_rows if not isinstance(row.get("items"), list)]
    for row in from_files:
        filename = row.get("file_name") or row["name"]
        items = _parse_legacy_items(root / f"{filename}.txt", str(row.get("subject") or "english"))
        library_repository._replace_items(connection, str(row["id"]), items)

    index_path = root / "skills" / "index.json"
    index = _read_json(index_path, {"version": 1, "files": []})
    skills_repository.replace_index(index, connection)
    for entry in index.get("files", []):
        if isinstance(entry, dict) and entry.get("file"):
            source_path = root / "skills" / str(entry["file"])
            skills_repository.replace_source(str(entry["file"]), _read_json(source_path, {"skills": []}), connection)
            _record_source(connection, source_path)

    report_path = root / "report_history.json"
    report_repository.replace_all(_read_json(report_path, {"reports": []}), connection)
    model_path = root / "model-settings.json"
    if root == Path(config.DATA_DIR).resolve():
        configured = Path(config.MODEL_SETTINGS_FILE).resolve()
        # An external directory without a shared DB override has its own model store.
        if configured.parent == root or os.environ.get("SQLITE_DATABASE_PATH"):
            model_path = configured
    model_payload = _read_json(model_path, {})
    if model_payload: model_repository.write(model_payload, connection)
    for path in (registry_path, archive_path, index_path, report_path, model_path, *sorted(root.glob("*.txt"))):
        _record_source(connection, path)


def _migrate_legacy(
    db: SQLiteDatabase, root: Path, todo_root: Path, *, todo_only: bool = False,
) -> Dict[str, Any]:
    main_key, todo_key = _MAIN_MARKER + str(root), _TODO_MARKER + str(todo_root)
    result: Dict[str, Any] = {"todo_migrated": False, "todo_status": "already_migrated"}
    if not todo_only:
        result.update(database_path=str(db.path), migrated=False, status="already_migrated")

    with db.read() as connection:
        markers = _migration_markers(connection)
        if _valid_markers(markers) and any(k.startswith(_TODO_MARKER) for k in markers):
            if todo_only or any(k.startswith(_MAIN_MARKER) for k in markers):
                return result

    # Recheck after BEGIN IMMEDIATE. Decide both scopes before importing anything,
    # then commit the data, receipts and markers in one transaction.
    with db.transaction() as connection:
        markers = _migration_markers(connection)
        todo_status = _import_status(connection, markers, _TODO_MARKER, main_key)
        if not todo_only:
            # Without markers the empty-database check covers both scopes.
            status = _import_status(connection, markers, _MAIN_MARKER, todo_key) if markers else todo_status
            if status == "pending":
                _import_main(root, db, connection)
                _mark_imported(connection, main_key)
                status = "imported"
            result.update(migrated=status == "imported", status=status)
        if todo_status == "pending":
            _import_todo(todo_root, db, connection)
            _mark_imported(connection, todo_key)
            todo_status = "imported"
        result.update(todo_migrated=todo_status == "imported", todo_status=todo_status)
    if any(str(result.get(k, "")).startswith("protected_") for k in ("status", "todo_status")):
        logging.getLogger(__name__).warning(
            "Skipped unsafe legacy import (main=%s, todo=%s). Verify migration history before manual recovery.",
            result.get("status", "not_requested"), todo_status,
        )
    return result


def _mark_imported(connection: sqlite3.Connection, key: str) -> None:
    connection.execute(
        "INSERT INTO app_state(key,value,updated_at) VALUES(?,?,?)", (key, "1", _now())
    )


def migrate_todo_legacy_data(todo_root: str | Path, database: SQLiteDatabase | None = None) -> Dict[str, Any]:
    root = Path(todo_root).resolve()
    db = database or database_for_todo_root(root)
    parent = Path(config.DATA_DIR).resolve() if root == Path(config.TODO_DATA_DIR).resolve() else root.parent
    return _migrate_legacy(db, parent, root, todo_only=True)


def migrate_legacy_data(data_root: str | Path | None = None, database: SQLiteDatabase | None = None) -> Dict[str, Any]:
    root = Path(data_root or config.DATA_DIR).resolve()
    db = database or database_for_data_root(root)
    todo_root = (Path(config.TODO_DATA_DIR).resolve() if root == Path(config.DATA_DIR).resolve()
                 else (root / "learning-todo").resolve())
    return _migrate_legacy(db, root, todo_root)
