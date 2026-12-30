"""A relocated database must not be replaced with a different directory's JSON."""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pytest

from database import (
    LibraryRepository,
    ReportRepository,
    SQLiteDatabase,
    TodoRepository,
    migrate_legacy_data,
    migrate_todo_legacy_data,
)


def _write_sources(root, todo_only, *, stale=False):
    # Keep IDs and record counts identical so replacing values cannot go unnoticed.
    todo = root if todo_only else root / "learning-todo"
    todo.mkdir(parents=True, exist_ok=True)
    text, points = ("old", 1) if stale else ("latest", 7)
    sources = {
        todo / "reports.json": {"reports": [{"id": "todo", "summary": text}]},
        todo / "points-ledger.json": {
            "transactions": [{"id": "entry", "type": "spend", "points": points, "purpose": text}]
        },
    }
    if not todo_only:
        sources[root / "report_history.json"] = {
            "reports": [{"id": "quiz", "module": "english", "details": [{"answer": text}]}]
        }
        (root / "words.txt").write_text(text, encoding="utf-8")
    for path, payload in sources.items():
        path.write_text(json.dumps(payload), encoding="utf-8")


def _snapshot(db):
    tables = (
        "practice_reports", "practice_report_items", "todo_reports", "points_ledger",
        "libraries", "library_items", "app_state", "data_migration_sources", "schema_migrations",
    )
    with db.read() as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        return {
            table: [tuple(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY 1, 2")]
            for table in tables
        }


@pytest.mark.parametrize("todo_only", [False, True], ids=["full", "standalone-todo"])
@pytest.mark.parametrize("stale", [False, True], ids=["missing-files", "stale-files"])
def test_relocated_database_preserves_values_and_original_migration_evidence(tmp_path, todo_only, stale):
    migrate = migrate_todo_legacy_data if todo_only else migrate_legacy_data
    flag = "todo_migrated" if todo_only else "migrated"
    original, moved = tmp_path / "original", tmp_path / "moved"
    _write_sources(original, todo_only)
    db = SQLiteDatabase(original / "learning-center.sqlite3")
    assert migrate(original, db)[flag] is True
    before = _snapshot(db)
    assert before["todo_reports"] and before["points_ledger"]
    if not todo_only:
        assert before["practice_reports"] and before["practice_report_items"] and before["library_items"]
    assert before["app_state"] and before["data_migration_sources"]

    moved.mkdir()
    destination = moved / db.path.name
    with db.read() as source, closing(sqlite3.connect(destination)) as target:
        source.backup(target)
    if stale:
        _write_sources(moved, todo_only, stale=True)

    for _ in range(2):
        restored = SQLiteDatabase(destination)
        result = migrate(moved, restored)
        assert _snapshot(restored) == before
        assert result[flag] is False
    assert _snapshot(db) == before


@pytest.mark.parametrize("todo_only", [False, True], ids=["full", "standalone-todo"])
@pytest.mark.parametrize("malformed", [False, True], ids=["stale", "invalid-json"])
def test_populated_database_without_migration_markers_is_not_a_blank_install(tmp_path, todo_only, malformed):
    db = SQLiteDatabase(tmp_path / "learning-center.sqlite3")
    if todo_only:
        TodoRepository(db).replace_ledger({"transactions": [{"id": "entry", "points": 7}]})
        migrate, flag = migrate_todo_legacy_data, "todo_migrated"
    else:
        ReportRepository(db).append({"id": "quiz", "details": [{"answer": "latest"}]})
        migrate, flag = migrate_legacy_data, "migrated"

    before = _snapshot(db)
    assert not before["app_state"] and not before["data_migration_sources"]
    _write_sources(tmp_path, todo_only, stale=True)
    if malformed:
        legacy_file = "reports.json" if todo_only else "report_history.json"
        (tmp_path / legacy_file).write_text("{", encoding="utf-8")
    result = migrate(tmp_path, db)
    assert _snapshot(db) == before
    assert result[flag] is False


@pytest.mark.parametrize("todo_only", [False, True], ids=["full", "standalone-todo"])
def test_empty_but_previously_migrated_database_does_not_resurrect_stale_records(tmp_path, todo_only):
    # The previous marker is the only evidence of migration when there are no rows.
    migrate = migrate_todo_legacy_data if todo_only else migrate_legacy_data
    flag = "todo_migrated" if todo_only else "migrated"
    original, moved = tmp_path / "original", tmp_path / "moved"
    original.mkdir()
    db = SQLiteDatabase(tmp_path / "shared.sqlite3")
    assert migrate(original, db)[flag] is True
    before = _snapshot(db)
    assert before["app_state"] and not before["data_migration_sources"]

    _write_sources(moved, todo_only, stale=True)
    result = migrate(moved, db)
    assert _snapshot(db) == before
    assert result[flag] is False


@pytest.mark.parametrize("existing_scope", ["main", "todo"])
def test_partial_markers_do_not_authorize_import_from_another_root(tmp_path, existing_scope):
    db = SQLiteDatabase(tmp_path / "shared.sqlite3")
    original, moved = tmp_path / "original", tmp_path / "moved"
    previous = {
        "main": f"legacy_migrated:{original.resolve()}",
        "todo": f"todo_legacy_migrated:{original.resolve() / 'learning-todo'}",
    }
    with db.transaction() as connection:
        connection.execute(
            "INSERT INTO app_state(key,value,updated_at) VALUES(?, '1', '2026-01-01')",
            (previous[existing_scope],),
        )
    before = _snapshot(db)
    _write_sources(moved, todo_only=False, stale=True)

    result = migrate_legacy_data(moved, db)
    assert _snapshot(db) == before
    assert result["migrated"] is False
    assert result["todo_migrated"] is False
    assert migrate_todo_legacy_data(moved / "learning-todo", db)["todo_migrated"] is False
    assert _snapshot(db) == before


def test_two_concurrent_source_directories_import_one_consistent_dataset(tmp_path):
    roots = (tmp_path / "first", tmp_path / "second")
    _write_sources(roots[0], todo_only=False)
    _write_sources(roots[1], todo_only=False, stale=True)
    db = SQLiteDatabase(tmp_path / "shared.sqlite3")
    db.initialize()
    ready = Barrier(2)

    def worker(root):
        independent_db = SQLiteDatabase(db.path)
        independent_db.initialize()
        ready.wait(timeout=10)
        return migrate_legacy_data(root, independent_db)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(worker, roots))
    outcomes = [(result["migrated"], result["todo_migrated"]) for result in results]
    assert sorted(outcomes) == [(False, False), (True, True)]
    winner = outcomes.index((True, True))
    chosen = roots[winner].resolve()
    text, points = (("latest", 7), ("old", 1))[winner]

    assert LibraryRepository(db).get_items("words") == [text]
    assert ReportRepository(db).read_all()["reports"][0]["details"] == [{"answer": text}]
    assert TodoRepository(db).read_reports()["reports"] == [{"id": "todo", "summary": text}]
    assert TodoRepository(db).read_ledger()["transactions"] == [
        {"id": "entry", "type": "spend", "points": points, "purpose": text}
    ]
    snapshot = _snapshot(db)
    assert {row[0] for row in snapshot["app_state"]} == {
        f"legacy_migrated:{chosen}", f"todo_legacy_migrated:{chosen / 'learning-todo'}",
    }
    assert {row[0] for row in snapshot["data_migration_sources"]} == {
        str(file) for file in chosen.rglob("*") if file.is_file()
    }
