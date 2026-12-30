"""Read old SQLite libraries without normalizing records or touching TXT sources."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from config import config
from services.library_admin_service import LibraryAdminService


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.delenv("SQLITE_DATABASE_PATH", raising=False)
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    return LibraryAdminService()


def _seed(service, key, name, alias, *, subject="english", kind=None, archived=False):
    with service._database.transaction() as conn:
        conn.execute(
            """INSERT INTO libraries(id, subject, name, legacy_file_name, library_type,
                      enabled, archived, created_at, updated_at, extra_json)
               VALUES(?, ?, ?, ?, ?, ?, ?, '2026-01-01', '2026-01-01', '{"source":"fixture"}')""",
            (key, subject, name, alias, kind, not archived, archived),
        )
        conn.execute(
            """INSERT INTO library_items(library_id, content, normalized_content, sort_order, created_at, updated_at)
               VALUES(?, ?, ?, 0, '2026-01-01', '2026-01-01')""",
            (key, key, key),
        )


def _snapshot(service):
    with service._database.read() as conn:
        return {
            table: [tuple(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY 1")]
            for table in ("libraries", "library_items", "app_state", "data_migration_sources")
        }


@pytest.mark.parametrize("alias", [None, ""])
def test_missing_old_filename_uses_display_name_for_reads_and_writes(service, alias):
    _seed(service, "active", "Study", alias)
    before = _snapshot(service)
    assert service._repository.list_file_names() == ["Study"]
    assert service.get_library("active")["items"] == ["active"]
    assert service.get_enabled_library_names("english") == ["Study"]
    assert _snapshot(service) == before

    service._repository.replace_items("Study", ["a", "b"])
    assert LibraryAdminService().get_library_items("Study") == ["a", "b"]
    service.replace_library_items("active", ["c", "c"])
    assert LibraryAdminService().get_library("active")["items"] == ["c", "c"]
    with service._database.read() as conn:
        assert conn.execute("SELECT legacy_file_name FROM libraries WHERE id='active'").fetchone()[0] == alias


def test_conflicting_fallback_and_historical_alias_never_edit_the_wrong_library(service):
    _seed(service, "first", "Same", None)
    _seed(service, "second", "Different", "Same", archived=True)
    before = _snapshot(service)
    with pytest.raises(ValueError):
        service.replace_library_items("first", ["replacement"])
    assert _snapshot(service) == before


def test_untyped_chinese_libraries_keep_question_modes_without_startup_writes(service):
    for key, name in (("01", "chinese_words"), ("02", "chinese_idioms"), ("03", "chinese_conjunctions")):
        _seed(service, key, name, name, subject="chinese")
    _seed(service, "04", "chinese_words_exceptions", "custom", subject="chinese", kind="conj_fill")
    _seed(service, "05", "chinese_idioms_old", "past", subject="chinese", archived=True)
    before = _snapshot(service)

    assert service.get_enabled_library_names("chinese", "idiom_fill") == ["chinese_idioms"]
    assert service.resolve_enabled_library("chinese", library_type="idiom_fill")["id"] == "02"
    assert service.get_library("01")["library_type"] == "word_discrim"
    assert service.get_library("03")["library_type"] == "conj_fill"
    assert service.get_library("04")["library_type"] == "conj_fill"
    assert service.get_library("05")["library_type"] == "idiom_fill"
    assert _snapshot(service) == before


@pytest.mark.parametrize("archived", [False, True], ids=["active", "archived"])
@pytest.mark.parametrize("reserved", ["Visible", "old-source"])
def test_rename_rejects_reserved_names_and_aliases_without_moving_source(service, tmp_path, archived, reserved):
    _seed(service, "first", "Visible", "old-source", archived=archived)
    _seed(service, "second", "Next", "next-source")
    source = tmp_path / "next-source.txt"
    source.write_text("original", encoding="utf-8")
    before = _snapshot(service)

    with pytest.raises(ValueError):
        service.update_library("second", name=reserved)
    assert _snapshot(service) == before
    assert source.read_text(encoding="utf-8") == "original"
    assert not (tmp_path / f"{reserved}.txt").exists()


def test_rename_preserves_old_source_and_public_name_across_archive_cycle(service, tmp_path):
    _seed(service, "active", "Visible", "old-source")
    _seed(service, "other", "Untouched", None)
    source = tmp_path / "old-source.txt"
    source.write_text("legacy text", encoding="utf-8")
    before = _snapshot(service)
    assert service.get_public_library_info("old-source")["name"] == "Visible"
    updated = service.update_library("active", name="New")
    assert updated["file_name"] == "old-source"
    assert service.get_public_library_info("New")["name"] == "New"
    assert service.get_library_items("New") == ["active"]
    after = _snapshot(service)
    assert after["library_items"] == before["library_items"]
    assert after["libraries"][1] == before["libraries"][1]

    service.set_library_archived("active", True)
    assert service.get_library("active")["items"] == ["active"]
    assert service.get_library_items("old-source") == []
    with pytest.raises(ValueError):
        service.update_library("active", name="Other")
    service.set_library_archived("active", False)
    service.set_library_enabled("active", True)
    restarted = LibraryAdminService()
    alias = restarted.resolve_enabled_library("english", "New")["file_name"]
    assert restarted.get_public_library_info(alias)["name"] == "New"
    assert restarted.get_library_items(alias) == ["active"]
    assert _snapshot(restarted)["libraries"][1] == before["libraries"][1]
    assert source.read_text(encoding="utf-8") == "legacy text"
    assert not (tmp_path / "New.txt").exists()


@pytest.mark.parametrize("archived", [False, True], ids=["active", "archived"])
def test_create_and_merge_cannot_reuse_alias_after_rename(service, archived):
    _seed(service, "original", "Old", "Old")
    _seed(service, "left", "Left", "Left")
    _seed(service, "right", "Right", "Right")
    service.update_library("original", name="New")
    if archived:
        service.set_library_archived("original", True)
    before = _snapshot(service)
    sources = [{"library_id": key, "action": "archive"} for key in ("left", "right")]

    with pytest.raises(ValueError):
        service.create_library("english", "Old", ["replacement"])
    with pytest.raises(ValueError):
        service.preview_library_merge(sources, "Old")
    with pytest.raises(ValueError):
        service.merge_libraries(sources, "Old", "invalid-preview")
    assert _snapshot(service) == before
    assert service.get_library("original")["items"] == ["original"]


def test_competing_creates_cannot_replace_the_winners_items(service):
    ready = Barrier(2)

    def create(word):
        worker = LibraryAdminService()
        worker._database.initialize()
        ready.wait(timeout=10)
        try:
            return worker.create_library("english", "Shared", [word])
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(create, ["apple", "pear"]))
    winners = [result for result in results if result]
    assert len(winners) == len(service.list_libraries()) == 1
    expected = "apple" if results[0] else "pear"
    assert service.get_library(winners[0]["id"])["items"] == [expected]


def test_word_write_failure_rolls_back_new_library(service):
    with service._database.transaction() as conn:
        conn.execute("""CREATE TRIGGER reject_item BEFORE INSERT ON library_items
                        BEGIN SELECT RAISE(ABORT, 'simulated failure'); END""")
    before = _snapshot(service)
    with pytest.raises(sqlite3.IntegrityError):
        service.create_library("english", "Incomplete", ["apple"])
    assert _snapshot(service) == before
    assert service._repository.get_items("Incomplete") == []


def test_archive_restore_and_status_preserve_all_item_ids_times_and_other_libraries(service):
    _seed(service, "target", "Current", "legacy-current")
    _seed(service, "other", "chinese_idioms", None, subject="chinese")
    _seed(service, "past", "Past", "legacy-past", archived=True)
    service.replace_library_items("target", ["apple", "pear", "apple"])
    before = _snapshot(service)

    def assert_unchanged():
        after = _snapshot(service)
        assert after["library_items"] == before["library_items"]
        assert [row for row in after["libraries"] if row[0] != "target"] == [
            row for row in before["libraries"] if row[0] != "target"
        ]

    disabled = service.set_library_enabled("target", False)
    assert not disabled["enabled"] and disabled["total_items"] == 3
    assert_unchanged()
    assert service.set_library_enabled("target", True)["enabled"]
    assert_unchanged()
    archived = service.set_library_archived("target", True)
    assert archived["archived"] and archived["archived_at"] and not archived["enabled"]
    assert archived["total_items"] == 3
    assert service.set_library_archived("target", True) == archived
    assert_unchanged()
    with pytest.raises(ValueError, match="词库不存在"):
        service.set_library_enabled("target", True)
    with pytest.raises(ValueError, match="归档词库"):
        service.replace_library_items("target", ["wrong"])
    assert_unchanged()

    restored = service.set_library_archived("target", False)
    assert not restored["archived"] and not restored["enabled"] and restored["archived_at"] is None
    assert restored["total_items"] == 3
    assert service.set_library_archived("target", False) == restored
    assert_unchanged()
    enabled = service.set_library_enabled("target", True)
    assert service.set_library_archived("target", False) == enabled
    assert LibraryAdminService().get_library("target")["items"] == ["apple", "pear", "apple"]
    assert_unchanged()


def test_edit_items_changes_only_target_and_rolls_back_when_metadata_write_fails(service):
    _seed(service, "target", "Current", None)
    _seed(service, "other", "chinese_idioms", "legacy-other", subject="chinese")
    _seed(service, "past", "Past", "legacy-past", archived=True)
    before = _snapshot(service)
    result = service.replace_library_items("target", [" apple ", "pear", "apple"])
    assert result["items"] == ["apple", "pear", "apple"]
    assert result["total_items"] == 3
    after = _snapshot(service)
    for table, index in (("libraries", 0), ("library_items", 1)):
        assert [row for row in after[table] if row[index] != "target"] == [
            row for row in before[table] if row[index] != "target"
        ]

    with service._database.transaction() as conn:
        conn.execute("""CREATE TRIGGER reject_timestamp BEFORE UPDATE OF updated_at ON libraries
                        WHEN OLD.id = 'target' BEGIN SELECT RAISE(ABORT, 'simulated failure'); END""")
    with pytest.raises(sqlite3.IntegrityError):
        service.replace_library_items("target", ["uncommitted"])
    assert _snapshot(service) == after


def test_archived_alias_conflict_does_not_break_admin_or_student_reads(service, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from api import admin, english

    _seed(service, "current", "Shared", None)
    _seed(service, "archived", "Past", "Shared", archived=True)
    _seed(service, "other", "Other", "other-source")
    before = _snapshot(service)
    monkeypatch.setattr(admin, "library_admin_service", service)
    monkeypatch.setattr(english.english_service, "library_admin_service", service)
    app = FastAPI()
    app.dependency_overrides[admin.require_admin_session] = lambda: True
    for prefix in ("", "/learningcenter"):
        app.include_router(admin.router, prefix=prefix)
        app.include_router(english.router, prefix=prefix)

    with TestClient(app) as client:
        for prefix in ("", "/learningcenter"):
            libraries = prefix + "/api/admin/libraries"
            response = client.get(libraries, params={"include_archived": True})
            assert response.status_code == 200 and response.json()["total"] == 3
            for key in ("current", "archived", "other"):
                assert client.get(f"{libraries}/{key}").json()["items"] == [key]
            assert set(client.get(prefix + "/api/english/libraries").json()) == {"Shared", "Other"}
            info = client.get(prefix + "/api/english/library/Shared").json()
            assert info["name"] == "Shared" and info["total_words"] == 1
            assert client.put(f"{libraries}/current/items", json={"items": ["bad"]}).status_code == 400
    assert _snapshot(service) == before


@pytest.mark.parametrize("original_alias", [None, "EnglishSource", "Chinese"])
def test_practice_keys_do_not_cross_languages_when_alias_shadows_a_display_name(service, original_alias):
    _seed(service, "apple", "English", original_alias)
    _seed(service, "果实", "Chinese", "English", subject="chinese", kind="word_discrim")
    before = _snapshot(service)
    for requested in (True, False):
        for subject, display, expected in (("english", "English", "apple"), ("chinese", "Chinese", "果实")):
            resolved = service.resolve_enabled_library(subject, display if requested else None)
            key = resolved["file_name"]
            assert service.get_library_items(key) == [expected]
            assert service.get_random_library_items(key, 1) == [expected]
            assert service.get_public_library_info(key)["name"] == display
            assert service.get_library(expected)["items"] == [expected]
    assert _snapshot(service) == before


def test_archived_display_name_cannot_resolve_to_another_active_library(service):
    _seed(service, "prior", "Old", "Source", archived=True)
    _seed(service, "live", "New", "Old")
    assert service.get_library_items("Old") == []
    assert service.get_library_items(service.resolve_enabled_library("english", "New")["file_name"]) == ["live"]
    assert service.get_library("live")["file_name"] == "Old"  # Retain the original admin metadata.
