import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from config import config
from database import (
    LibraryRepository,
    ModelSettingsRepository,
    ReportRepository,
    SQLiteDatabase,
    SkillsRepository,
    TodoRepository,
    migrate_legacy_data,
    migrate_todo_legacy_data,
)


def _write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_full_legacy_migration_creates_relational_records_without_changing_sources(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    registry = {
        "version": 1,
        "libraries": [{
            "id": "lib_active", "subject": "english", "name": "words",
            "file_name": "words", "enabled": True,
            "created_at": "2026-01-01T00:00:00Z", "updated_at": "2026-01-01T00:00:00Z",
        }],
    }
    archive = {
        "version": 1,
        "libraries": [{
            "id": "lib_archived", "subject": "chinese", "name": "idioms",
            "file_name": "idioms", "enabled": False, "archived": True,
            "archived_at": "2026-01-02T00:00:00Z", "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-02T00:00:00Z", "items": ["一心一意", "一心一意"],
        }],
    }
    _write_json(data / "library_registry.json", registry)
    _write_json(data / "library_archive.json", archive)
    (data / "words.txt").write_text("alpha, beta, beta", encoding="utf-8")
    _write_json(data / "skills" / "index.json", {"version": 1, "files": [{"file": "reading.json", "module": "reading", "section": "main", "enabled": True}]})
    _write_json(data / "skills" / "reading.json", {"version": 1, "module": "reading", "section": "main", "skills": [{"id": "skill_1", "grade": "G3", "topic": "Main Idea", "skill": "Identify", "detail": "Find the main idea", "question_types": ["multiple_choice"], "tags": ["reading"], "enabled": True, "sort_order": 0}]})
    _write_json(data / "report_history.json", {"version": 1, "reports": [{"id": "report_1", "created_at": "2026-01-03T10:00:00", "date": "2026-01-03", "module": "reading", "total_count": 2, "correct_count": 2, "details": []}]})
    _write_json(data / "model-settings.json", {"version": 1, "selected_model": "gpt-test", "updated_at": "2026-01-03T10:00:00Z"})

    todo = data / "learning-todo"
    _write_json(todo / "settings.json", {"version": 1, "timezone": "Asia/Shanghai", "recurrence_horizon_days": 400, "backup_retention": 50})
    _write_json(todo / "subjects.json", {"version": 1, "subjects": [{"id": "sub_1", "name": "阅读", "color": "#123456", "sort_order": 1, "enabled": True}]})
    _write_json(todo / "templates.json", {"version": 1, "templates": [{"id": "tpl_1", "subject_id": "sub_1", "title": "每日阅读", "repeat": "daily", "repeat_weekdays": [1, 2], "active": True}]})
    _write_json(todo / "reports.json", {"version": 1, "reports": [{"id": "todo_report_1", "summary": "完成良好"}]})
    _write_json(todo / "points-ledger.json", {"version": 1, "transactions": [{"id": "spend_1", "type": "spend", "points": 2, "purpose": "兑换", "created_at": "2026-01-03T12:00:00Z"}]})
    _write_json(todo / "tasks" / "2026-01.json", {"version": 1, "month": "2026-01", "tasks": [{"id": "task_1", "subject_id": "sub_1", "template_id": "tpl_1", "title": "阅读", "planned_date": "2026-01-03", "lifecycle_status": "active", "history": [{"type": "created", "at": "2026-01-01T00:00:00Z"}]}]})

    source_bytes = {path: path.read_bytes() for path in data.rglob("*.json")}
    database = SQLiteDatabase(data / "learning-center.sqlite3")
    result = migrate_legacy_data(data, database)

    assert result["migrated"] is True
    assert LibraryRepository(database).get_items("words") == ["alpha", "beta", "beta"]
    assert LibraryRepository(database).read_archive()["libraries"][0]["items"] == ["一心一意", "一心一意"]
    assert SkillsRepository(database).read_source("reading.json")["skills"][0]["question_types"] == ["multiple_choice"]
    assert ReportRepository(database).read_all()["reports"][0]["details"] == []
    assert TodoRepository(database).read_tasks("2026-01")["tasks"][0]["history"][0]["type"] == "created"
    assert all(path.read_bytes() == content for path, content in source_bytes.items())

    with database.read() as connection:
        assert connection.execute("SELECT COUNT(*) FROM library_items").fetchone()[0] == 5
        assert connection.execute("SELECT COUNT(*) FROM skill_question_types").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM todo_task_history").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM schema_migrations WHERE version=2").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM schema_migrations WHERE version=3").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM schema_migrations WHERE version=4").fetchone()[0] == 1
        assert "question_focus" in {
            row[1] for row in connection.execute("PRAGMA table_info(reading_sessions)")
        }
        assert connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='generation_jobs'").fetchone()[0] == "generation_jobs"
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []

    assert migrate_legacy_data(data, database)["migrated"] is False


def test_concurrent_worker_startup_runs_legacy_migration_only_once(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    _write_json(data / "library_registry.json", {"version": 1, "libraries": []})
    _write_json(data / "library_archive.json", {"version": 1, "libraries": []})
    _write_json(data / "skills" / "index.json", {"version": 1, "files": []})
    database_path = data / "learning-center.sqlite3"

    def migrate_from_worker():
        return migrate_legacy_data(data, SQLiteDatabase(database_path))["migrated"]

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: migrate_from_worker(), range(2)))

    assert sorted(results) == [False, True]
    with SQLiteDatabase(database_path).read() as connection:
        assert connection.execute("SELECT COUNT(*) FROM app_state WHERE key LIKE 'legacy_migrated:%'").fetchone()[0] == 1
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_schema_v4_preserves_existing_reading_sessions_and_defaults_focus(tmp_path):
    database_path = tmp_path / "learning-center.sqlite3"
    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
            CREATE TABLE reading_sessions (
                id TEXT PRIMARY KEY,
                access_token_hash TEXT NOT NULL,
                book_id TEXT NOT NULL,
                chapter_ids_json TEXT NOT NULL,
                status TEXT NOT NULL,
                question_count INTEGER NOT NULL,
                overall_level TEXT,
                student_summary TEXT,
                parent_summary TEXT,
                evaluation_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                completed_at TEXT
            );
            INSERT INTO schema_migrations(version, applied_at) VALUES(3, '2026-09-04T00:00:00Z');
            INSERT INTO reading_sessions(
                id, access_token_hash, book_id, chapter_ids_json, status, question_count,
                created_at, updated_at
            ) VALUES(
                'session_before_v4', 'hash', 'book_1', '["chapter_1"]', 'active', 4,
                '2026-09-04T00:00:00Z', '2026-09-04T00:00:00Z'
            );
            """
        )

    database = SQLiteDatabase(database_path)
    with database.read() as connection:
        row = connection.execute(
            "SELECT id, question_count, question_focus FROM reading_sessions WHERE id=?",
            ("session_before_v4",),
        ).fetchone()
        assert dict(row) == {
            "id": "session_before_v4", "question_count": 4, "question_focus": "mixed"
        }
        assert connection.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE version=4"
        ).fetchone()[0] == 1


def _mark_main(db, root):
    with db.transaction() as conn:
        conn.execute("INSERT INTO app_state VALUES (?, '1', '2026-01-01')",
                     (f"legacy_migrated:{root.resolve()}",))


def test_resume_only_empty_todo_at_original_location(tmp_path):
    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    _mark_main(db, tmp_path)
    (tmp_path / "report_history.json").write_text("{broken", encoding="utf-8")
    reports = [{"id": "todo", "summary": "original"}]
    _write_json(tmp_path / "learning-todo/reports.json", {"reports": reports})
    result = migrate_legacy_data(tmp_path, db)
    assert (result["status"], result["todo_status"]) == ("already_migrated", "imported")
    assert TodoRepository(db).read_reports()["reports"] == reports
    with db.read() as conn:
        assert conn.execute("SELECT updated_at FROM app_state WHERE key GLOB 'legacy_migrated:*'").fetchone()[0] == "2026-01-01"


def test_resume_main_after_independent_todo_import_preserves_ledger(tmp_path):
    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    todo = tmp_path / "learning-todo"
    ledger = [{"id": "saved", "points": 7, "purpose": "reward", "type": "spend"}]
    _write_json(todo / "points-ledger.json", {"transactions": ledger})
    assert migrate_todo_legacy_data(todo, db)["todo_migrated"]
    _write_json(todo / "points-ledger.json", {"transactions": []})
    (tmp_path / "words.txt").write_text("sample", encoding="utf-8")
    result = migrate_legacy_data(tmp_path, db)
    assert (result["status"], result["todo_status"]) == ("imported", "already_migrated")
    assert LibraryRepository(db).get_items("words") == ["sample"]
    assert TodoRepository(db).read_ledger()["transactions"] == ledger


def test_main_marker_cannot_authorize_replacing_existing_todo(tmp_path):
    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    _mark_main(db, tmp_path)
    saved = [{"id": "saved", "summary": "new"}]
    TodoRepository(db).replace_reports({"reports": saved})
    _write_json(tmp_path / "learning-todo/reports.json", {"reports": []})
    assert migrate_legacy_data(tmp_path, db)["todo_status"] == "protected_existing_data"
    assert TodoRepository(db).read_reports()["reports"] == saved


def test_failed_todo_import_rolls_back_both_scopes_and_can_retry(tmp_path):
    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    (tmp_path / "words.txt").write_text("sample", encoding="utf-8")
    todo = tmp_path / "learning-todo"
    _write_json(todo / "reports.json", {"reports": [{"id": "todo"}]})
    ledger = todo / "points-ledger.json"
    ledger.write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError):
        migrate_legacy_data(tmp_path, db)
    with db.read() as conn:
        for table in ("libraries", "library_items", "todo_reports", "data_migration_sources", "app_state"):
            assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
    _write_json(ledger, {"transactions": []})
    result = migrate_legacy_data(tmp_path, db)
    assert result["migrated"] and result["todo_migrated"]
    assert LibraryRepository(db).get_items("words") == ["sample"]
    assert TodoRepository(db).read_reports()["reports"] == [{"id": "todo"}]


@pytest.mark.parametrize("explicit_root", [False, True])
def test_shared_database_uses_configured_sources_on_first_import(tmp_path, monkeypatch, explicit_root):
    root, todo, model = tmp_path / "data", tmp_path / "tasks", tmp_path / "config/model.json"
    monkeypatch.setattr(config, "DATA_DIR", str(root))
    monkeypatch.setattr(config, "TODO_DATA_DIR", str(todo))
    monkeypatch.setattr(config, "MODEL_SETTINGS_FILE", str(model))
    db = SQLiteDatabase(tmp_path / "shared.sqlite3")
    monkeypatch.setenv("SQLITE_DATABASE_PATH", str(db.path))
    _write_json(model, {"selected_model": "configured"})
    _write_json(root / "model-settings.json", {"selected_model": "obsolete"})
    _write_json(root / "learning-todo/reports.json", {"reports": [{"id": "obsolete"}]})
    _write_json(todo / "reports.json", {"reports": [{"id": "valid"}]})
    result = migrate_legacy_data(root if explicit_root else None, db)
    assert result["migrated"] and result["todo_migrated"]
    assert ModelSettingsRepository(db).read()["selected_model"] == "configured"
    assert TodoRepository(db).read_reports()["reports"] == [{"id": "valid"}]


@pytest.mark.parametrize("name, kind", [
    ("chinese_conjunctions", "conj_fill"), ("chinese_idioms", "idiom_fill"), ("chinese_words", "word_discrim")
])
def test_first_txt_import_retains_legacy_chinese_types(tmp_path, name, kind):
    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    (tmp_path / f"{name}.txt").write_text("甲，乙", encoding="utf-8")
    migrate_legacy_data(tmp_path, db)
    repo = LibraryRepository(db)
    assert repo.read_registry()["libraries"][0]["library_type"] == kind
    assert repo.get_items(name) == ["甲", "乙"]


def test_progress_without_marker_blocks_import_and_stops_strict_cli(tmp_path):
    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    with db.transaction() as conn:
        conn.execute("INSERT INTO app_state VALUES ('map_progress', 'saved', '2026-01-01')")
    script = Path(__file__).resolve().parents[1] / "scripts/migrate_to_sqlite.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), "--require-safe-import"],
        cwd=tmp_path, env={**os.environ, "SQLITE_DATABASE_PATH": str(db.path)},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode != 0
    receipt = json.loads(result.stdout)
    assert receipt["todo_status"] == receipt["status"] == "protected_existing_data"
    with db.read() as conn:
        assert [tuple(r) for r in conn.execute("SELECT * FROM app_state")] == [
            ("map_progress", "saved", "2026-01-01")
        ]
        assert conn.execute("SELECT count(*) FROM data_migration_sources").fetchone()[0] == 0


@pytest.mark.parametrize("missing", ["main", "todo"])
def test_missing_marker_with_old_receipts_does_not_resurrect_deleted_rows(tmp_path, missing):
    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    todo = tmp_path / "learning-todo"
    _write_json(tmp_path / "report_history.json", {"reports": []})
    _write_json(todo / "reports.json", {"reports": []})
    migrate_legacy_data(tmp_path, db)
    with db.transaction() as conn:
        prefix = "legacy_migrated:" if missing == "main" else "todo_legacy_migrated:"
        conn.execute("DELETE FROM app_state WHERE key GLOB ?", (prefix + "*",))
        receipts = [tuple(r) for r in conn.execute("SELECT * FROM data_migration_sources ORDER BY 1")]
    _write_json(tmp_path / "report_history.json", {"reports": [{"id": "old", "module": "test"}]})
    _write_json(todo / "reports.json", {"reports": [{"id": "old"}]})
    result = migrate_legacy_data(tmp_path, db)
    assert result["status" if missing == "main" else "todo_status"] == "protected_existing_data"
    with db.read() as conn:
        assert [tuple(r) for r in conn.execute("SELECT * FROM data_migration_sources ORDER BY 1")] == receipts
        assert conn.execute("SELECT count(*) FROM app_state").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM practice_reports").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM todo_reports").fetchone()[0] == 0


def test_unrecognized_marker_value_blocks_automatic_import(tmp_path):
    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    _mark_main(db, tmp_path)
    with db.transaction() as conn:
        conn.execute("UPDATE app_state SET value='unknown'")
    result = migrate_legacy_data(tmp_path, db)
    assert result["status"] == result["todo_status"] == "protected_existing_data"
    with db.read() as conn:
        assert [r[0] for r in conn.execute("SELECT value FROM app_state")] == ["unknown"]


@pytest.mark.parametrize("items", [[], ["kept", "kept", "last"]], ids=["empty", "nonempty"])
@pytest.mark.parametrize("stale_txt", [False, True], ids=["missing-txt", "stale-txt"])
@pytest.mark.parametrize("archive_file", ["current", "past"], ids=["same-filename", "renamed"])
def test_archived_items_win_when_registry_still_contains_same_id(tmp_path, items, stale_txt, archive_file):
    # An interrupted archive can leave the same ID in both legacy JSON files.
    # Even a renamed TXT from the old active entry must not become a new library.
    active = {"id": "shared", "subject": "english", "name": "Study", "file_name": "current", "enabled": True}
    archived = {
        **active, "file_name": archive_file, "archived": True, "enabled": False,
        "archived_at": "2026-01-02T00:00:00Z", "items": items,
    }
    _write_json(tmp_path / "library_registry.json", {"libraries": [active]})
    _write_json(tmp_path / "library_archive.json", {"libraries": [archived]})
    if stale_txt:
        (tmp_path / "current.txt").write_text("stale, obsolete", encoding="utf-8")
    (tmp_path / "unrelated.txt").write_text("other", encoding="utf-8")
    sources = {path: path.read_bytes() for path in tmp_path.iterdir()}

    db = SQLiteDatabase(tmp_path / "db.sqlite3")
    repo = LibraryRepository(db)
    for first_import in (True, False):
        assert migrate_legacy_data(tmp_path, db)["migrated"] is first_import
        assert [row["file_name"] for row in repo.read_registry()["libraries"]] == ["unrelated"]
        assert repo.get_items("unrelated") == ["other"]
        [saved] = repo.read_archive()["libraries"]
        assert {key: saved[key] for key in archived} == archived
        assert all(path.read_bytes() == contents for path, contents in sources.items())
