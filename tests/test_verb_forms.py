from fastapi.testclient import TestClient

from main import app


def test_english_verb_entry_and_both_mounts():
    with TestClient(app) as client:
        for prefix in ("", "/learningcenter"):
            home = client.get(f"{prefix}/english")
            assert home.is_success
            assert 'id="verb-forms-card"' in home.text
            assert 'id="map-test-card"' not in home.text
            assert 'id="map-test-section"' in home.text
            assert 'id="map-sprint-card"' in home.text
            page = client.get(f"{prefix}/english/verb-forms")
            assert page.is_success
            assert "过去式和分词" in page.text
            for name in ("sheet.js", "style.css", "practice.js", "bank.js"):
                assert client.get(f"{prefix}/static/verb_forms/{name}").is_success


def test_verb_rounds_are_atomic_and_shared_across_devices(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from database import database_for_data_root

    monkeypatch.setenv("SQLITE_DATABASE_PATH", str(tmp_path / "rounds.sqlite3"))
    db = database_for_data_root()
    with db.transaction() as conn:
        conn.execute("INSERT INTO app_state VALUES ('other_progress', 'untouched', CURRENT_TIMESTAMP)")

    path = "/api/english/verb-forms/next"
    with TestClient(app) as phone, TestClient(app) as laptop:
        assert phone.post(path, headers={"sec-fetch-site": "cross-site"}).status_code == 403
        assert phone.get(path).status_code == 405

        def draw(i):
            client, prefix = (phone, "") if i % 2 else (laptop, "/learningcenter")
            res = client.post(prefix + path)
            assert res.status_code == 200
            assert "no-store" in res.headers["cache-control"]
            return res.json()["sequence"]

        with ThreadPoolExecutor(max_workers=8) as pool:
            assert sorted(pool.map(draw, range(32))) == list(range(1, 33))
    with TestClient(app) as new_device:
        assert new_device.post(path).json() == {"sequence": 33}
    with db.read() as conn:
        assert conn.execute("SELECT value FROM app_state WHERE key='other_progress'").fetchone()[0] == "untouched"
        assert conn.execute("SELECT value FROM app_state WHERE key='verb_forms_sequence_v1'").fetchone()[0] == "33"
