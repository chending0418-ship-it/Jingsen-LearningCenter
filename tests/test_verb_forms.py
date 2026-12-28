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


def test_answer_keys_match_the_client_for_a_full_rotation():
    import json
    from pathlib import Path
    import shutil
    import subprocess
    import pytest
    from services.verb_mistakes import answer_key

    if not shutil.which('node'):
        pytest.skip('JS cross-check requires Node')
    output = subprocess.check_output(
        ['node', '--input-type=module', '-e', """
        import {paperFor} from './static/verb_forms/practice.js';
        const keys = Array.from({length: 130}, (_, i) => Object.fromEntries(
            paperFor(i + 1).flatMap(q => q.blanks.map(({base, form, answers}) => [base, {form, answers}]))
        ));
        console.log(JSON.stringify(keys));
        """], cwd=Path(__file__).resolve().parents[1])
    assert json.loads(output) == [answer_key(i) for i in range(1, 131)]


def test_verb_first_errors_are_private_immutable_and_idempotent(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import json
    from database import SQLiteDatabase

    path = tmp_path / 'verb-history.sqlite3'
    monkeypatch.setenv('SQLITE_DATABASE_PATH', str(path))
    db = SQLiteDatabase(path)

    def history():
        with db.read() as conn:
            rows = conn.execute("""SELECT m.*, s.key_json FROM verb_form_mistakes m
                                   JOIN verb_form_sheets s USING (sequence)
                                   ORDER BY first_at DESC, sequence DESC, base""")
            result = []
            for row in rows:
                record = dict(row)
                record.update(json.loads(record.pop('key_json'))[record['base']])
                result.append(record)
            return result

    draw = '/api/english/verb-forms/next'
    save = '/api/english/verb-forms/mistakes'
    admin = '/api/admin/verb-forms/mistakes'
    page = '/admin/learningcenter/verb-forms'
    cross = {'sec-fetch-site': 'cross-site'}
    with TestClient(app) as student:
        for prefix in ('', '/learningcenter'):
            assert student.get(prefix + admin).status_code == 404
            assert student.get(prefix + save).status_code == 405
        assert student.get(page, follow_redirects=False).status_code == 404
        assert history() == []

        other = student.post(draw)
        sheet = student.post('/learningcenter' + draw)
        payload = {**sheet.json(), 'token': sheet.headers['x-verb-sheet'],
                   'mistakes': {'fall': 'falled', 'go': 'went'}}
        assert payload['sequence'] == 2
        assert student.post(save, json=payload, headers=cross).status_code == 403
        assert student.post(save, json=dict(payload, token=other.headers['x-verb-sheet'])).status_code == 404
        for bad in ({'mistakes': {}}, {'mistakes': {'fall': ' FeLL '}}, {'mistakes': {'fall': '  '}},
                    {'mistakes': {'fall': 'falled', 'go': 'gone'}}, {'mistakes': {'invented': 'x'}},
                    {'mistakes': {'fall': 'x' * 33}}, {'corrections': {'hurt': 'hurt'}},
                    {'corrections': {'fall': 'fallen'}}, {'corrected_at': 'fake'}):
            assert student.post(save, json={**payload, **bad}).status_code == 422
        assert history() == []

        def post(body):
            result = student.post('/learningcenter' + save, json=body)
            assert result.json() == {'saved': True}
            assert 'no-store' in result.headers['cache-control']

        post(payload)
        rows = history()
        assert len(rows) == 2
        fall, go = rows
        assert fall == {'sequence': 2, 'base': 'fall', 'form': '过去式', 'first_answer': 'falled',
                        'answers': ['fell'], 'first_at': fall['first_at'], 'corrected_at': None}
        assert (go['base'], go['first_answer'], go['form'], go['answers']) == ('go', 'went', '过去分词', ['gone'])
        assert student.post(save, json=dict(payload, mistakes={'fall': 'fall', 'go': 'went'})).status_code == 422
        post(dict(payload, corrections={'fall': ' FeLL '}))
        fixed, unfixed = history()
        assert fixed['corrected_at'] and unfixed == go
        assert fixed == dict(fall, corrected_at=fixed['corrected_at'])
        # Delayed originals, duplicates and corrections can arrive out of order.
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(post, [payload, dict(payload, corrections={'fall': 'fell', 'go': 'gone'})] * 4))
        fixed_again, done = history()
        assert fixed_again == fixed and done['corrected_at'] and done['first_answer'] == 'went'
        assert student.get(admin).status_code == 404

        for _ in range(11):
            sheet = student.post(draw)
        assert sheet.json()['sequence'] == 13
        # A correction may reach the server before the original submission.
        post({**sheet.json(), 'token': sheet.headers['x-verb-sheet'],
              'mistakes': {'fall': 'fallled'}, 'corrections': {'fall': 'fell'}})
        latest, old, old_pp = history()
        assert latest['first_answer'] == 'fallled' and latest['corrected_at']
        assert (old, old_pp) == (fixed, done)
        assert 'falled' not in student.get('/api/reports/history').text

    # An old database can be reopened and unused permits pruned without losing records.
    db = SQLiteDatabase(path)
    with db.transaction() as conn:
        conn.execute("UPDATE verb_form_sheets SET issued_at='2000-01-01 00:00:00'")
    with TestClient(app) as client:
        assert client.post(draw).json()['sequence'] == 14
    with db.read() as conn:
        assert conn.execute('SELECT COUNT(*) FROM verb_form_mistakes').fetchone()[0] == 3
        assert [r[0] for r in conn.execute('SELECT sequence FROM verb_form_sheets ORDER BY sequence')] == [2, 13, 14]
        assert not conn.execute('PRAGMA foreign_key_check').fetchall()
        assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'


def test_verb_upgrade_preserves_existing_sequence(tmp_path):
    from database import SQLiteDatabase
    path = tmp_path / 'before.sqlite3'
    with SQLiteDatabase(path).transaction() as conn:
        conn.execute('DROP TABLE verb_form_mistakes')
        conn.execute('DROP TABLE verb_form_sheets')
        conn.execute('DELETE FROM schema_migrations WHERE version=14')
        previous = conn.execute('SELECT applied_at FROM schema_migrations WHERE version=13').fetchone()
        conn.execute("INSERT INTO app_state VALUES('verb_forms_sequence_v1', '22', CURRENT_TIMESTAMP)")
    with SQLiteDatabase(path).read() as conn:
        assert conn.execute("SELECT value FROM app_state WHERE key='verb_forms_sequence_v1'").fetchone()[0] == '22'
        assert conn.execute('SELECT COUNT(*) FROM schema_migrations WHERE version=14').fetchone()[0] == 1
        # Installing verb history must never mark an unrelated migration as done.
        assert conn.execute('SELECT applied_at FROM schema_migrations WHERE version=13').fetchone() == previous
        assert conn.execute('SELECT COUNT(*) FROM verb_form_mistakes').fetchone()[0] == 0
