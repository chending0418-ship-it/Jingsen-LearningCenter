"""Importing routers must not touch user data. Only ASGI startup owns legacy import."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from config import config
from database import LibraryRepository, database_for_data_root
from services.library_admin_service import LibraryAdminService


def test_fresh_import_opens_no_database_or_data_files(tmp_path):
    # A new interpreter avoids false passes from previously cached router imports.
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]),
               OPENAI_API_KEY="", SQLITE_DATABASE_PATH=str(tmp_path / "db.sqlite3"),
               MODEL_SETTINGS_FILE=str(tmp_path / "data/model-settings.json"),
               TODO_DATA_DIR=str(tmp_path / "data/learning-todo"))
    subprocess.run([sys.executable, "-B", "-c", """
from pathlib import Path
from unittest.mock import patch
from config import config
config.DATA_DIR = str(Path.cwd() / "data")
with (
    patch("sqlite3.connect", side_effect=AssertionError("import opened SQLite")),
    patch("database.SQLiteDatabase.initialize", side_effect=AssertionError("import initialized DB")),
    patch("database.migrate_legacy_data", side_effect=AssertionError("import migrated data")),
    patch("database.migrate_todo_legacy_data", side_effect=AssertionError("import migrated Todo")),
    patch("openai.OpenAI", side_effect=AssertionError("import initialized AI client")),
):
    import api.admin, api.english, api.report_history, api.skills, api.vocabulary_skills
    import main
    assert main.app.routes
"""], cwd=tmp_path, env=env, check=True, timeout=60)
    assert list(tmp_path.iterdir()) == []


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.delenv("SQLITE_DATABASE_PATH", raising=False)
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(config, "MODEL_SETTINGS_FILE", str(tmp_path / "model-settings.json"))
    monkeypatch.setattr(config, "TODO_DATA_DIR", str(tmp_path / "learning-todo"))
    return tmp_path


def test_startup_imports_once_before_reading_model_and_never_during_requests(data_dir, monkeypatch):
    import main
    import services.model_settings_service as settings

    (data_dir / "words.txt").write_text("apple, pear", encoding="utf-8")
    model = data_dir / "model-settings.json"
    model.write_text('{"selected_model": "fixture-model"}', encoding="utf-8")
    monkeypatch.setattr(settings, "_model_settings_service", None)
    migrated = []
    migrate = main.migrate_legacy_data

    def record_migration():
        result = migrate()
        migrated.append(result["migrated"])
        return result

    monkeypatch.setattr(main, "migrate_legacy_data", record_migration)
    for expected in ([True], [True, False]):
        with TestClient(main.app) as client:
            assert migrated == expected
            for url in ("/health", "/learningcenter/health"):
                assert client.get(url).json()["model"] == "fixture-model"
            assert LibraryAdminService().get_library_items("words") == ["apple", "pear"]
            with database_for_data_root().read() as connection:
                assert connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] >= 14
        assert migrated == expected
        model.write_text('{"selected_model": "obsolete-model"}', encoding="utf-8")
        (data_dir / "words.txt").write_text("obsolete", encoding="utf-8")


def test_constructing_library_service_preserves_exact_rows_without_legacy_files(data_dir):
    db = database_for_data_root(data_dir)
    repo = LibraryRepository(db)
    repo.replace_registry({"libraries": [
        {"id": "active", "subject": "english", "name": "Study", "file_name": "legacy-active",
         "enabled": True, "source_metadata": {"lesson": 7}},
    ]})
    repo.replace_items("legacy-active", ["red", "green"])
    repo.replace_archive({"libraries": [
        {"id": "archive", "subject": "english", "name": "Past", "file_name": "legacy-archive",
         "items": ["one", "one", "two"], "archived_at": "2026-11-01T10:00:00Z", "source_id": "old-7"},
    ]})

    def snapshot():
        with db.read() as conn:
            return {
                table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY 1")]
                for table in ("libraries", "library_items", "app_state", "data_migration_sources")
            }

    before = snapshot()
    for _ in range(2):
        service = LibraryAdminService()
        assert service.get_library("active")["items"] == ["red", "green"]
        assert service.get_library("archive")["items"] == ["one", "one", "two"]
        assert snapshot() == before


def test_external_model_file_cannot_seed_existing_shared_database(data_dir, monkeypatch):
    from services.model_settings_service import ModelSettingsService

    db = database_for_data_root(data_dir)
    with db.transaction() as conn:
        conn.execute("INSERT INTO app_state VALUES ('existing-progress', 'saved', '2026-12-01')")
    monkeypatch.setenv("SQLITE_DATABASE_PATH", str(db.path))
    legacy = data_dir / "old-copy" / "model-settings.json"
    legacy.parent.mkdir()
    legacy.write_text('{"selected_model": "obsolete"}', encoding="utf-8")
    service = ModelSettingsService(settings_path=str(legacy), fallback_model="fallback")
    assert service.get_selected_model() == "fallback"
    with db.read() as conn:
        assert conn.execute("SELECT COUNT(*) FROM model_settings").fetchone()[0] == 0


def test_failed_initial_import_prevents_serving_and_can_be_retried(data_dir, monkeypatch):
    import main
    import services.model_settings_service as settings

    monkeypatch.setattr(settings, "_model_settings_service", None)
    (data_dir / "words.txt").write_text("retry", encoding="utf-8")
    todo = data_dir / "learning-todo"
    todo.mkdir()
    broken = todo / "reports.json"
    broken.write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError):
        with TestClient(main.app):
            pytest.fail("An incomplete first migration must block startup")
    with database_for_data_root().read() as conn:
        assert conn.execute("SELECT count(*) FROM libraries").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM app_state").fetchone()[0] == 0
    broken.write_text('{"reports": []}', encoding="utf-8")
    with TestClient(main.app) as client:
        assert client.get("/health").status_code == 200
        assert LibraryAdminService().get_library_items("words") == ["retry"]


@pytest.mark.parametrize("has_history", [True, False])
def test_external_model_store_only_seeds_a_fresh_database(data_dir, has_history):
    from services.model_settings_service import ModelSettingsService

    folder = data_dir / "separate"
    db = database_for_data_root(folder)
    if has_history:
        with db.transaction() as conn:
            conn.execute("INSERT INTO app_state VALUES ('progress', 'saved', '2026-01-01')")
    path = folder / "legacy-model.json"
    path.write_text('{"selected_model":"external"}', encoding="utf-8")
    for _ in range(2):
        service = ModelSettingsService(settings_path=str(path), fallback_model="fallback")
        assert service.get_selected_model() == ("fallback" if has_history else "external")
        path.write_text("{broken", encoding="utf-8")
    with db.read() as conn:
        for table in ("model_settings", "data_migration_sources"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == int(not has_history)
