import json
from collections import defaultdict
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "static" / "map_sprint"
BANK = json.loads((ASSETS / "bank.json").read_text(encoding="utf-8"))


def test_source_numbering_and_topic_coverage():
    by_source = defaultdict(list)
    topics = {topic["id"] for topic in BANK["topics"]}
    assert len(topics) == len(BANK["topics"])
    assert topics == {question["topic"] for question in BANK["questions"]}
    seen = set()
    for question in BANK["questions"]:
        content = (question["prompt"], json.dumps(question["fields"], sort_keys=True))
        assert content not in seen
        seen.add(content)
        if not question["id"].startswith("p"):
            assert (ASSETS / "original" / (question["id"] + ".webp")).is_file()
        for ref in [question, *question.get("alsoFrom", [])]:
            source, number = ref["id"].rsplit("-", 1)
            assert int(number) == ref["n"]
            assert 1 <= ref["page"] <= ref.get("endPage", ref["page"])
            by_source[source].append(ref["n"])
    expected = {"p1": 43, "p2": 43, "l12": 27, "l12-hw": 16, "l34": 48, "l5": 49, "l6": 49,
                "m1128": 43, "m1114": 43}
    assert set(by_source) == set(expected)
    for source, count in expected.items():
        assert sorted(by_source[source]) == list(range(1, count + 1))


def test_each_part_of_every_source_question_can_be_graded():
    for question in BANK["questions"]:
        assert question["prompt"].strip() and question["explanation"].strip()
        assert question["fields"]
        for field in question["fields"]:
            if "text" in field:
                assert field["text"].strip()
                continue
            assert all(option.strip() for option in field["choices"])
            for answer in [field["answer"], *field.get("alternatives", [])]:
                assert len(answer) == len(field["answer"]) > 0
                assert answer == sorted(set(answer))
                assert all(1 <= n <= len(field["choices"]) for n in answer)


def test_shared_progress_merges_concurrent_and_replayed_answers(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from fastapi.testclient import TestClient
    from config import config
    from main import app

    monkeypatch.setenv("SQLITE_DATABASE_PATH", str(tmp_path / "practice.sqlite3"))
    monkeypatch.setattr(config, "FAMILY_CHAT_PASSWORD", "map-test-family")
    url = "/learningcenter/api/map-sprint/progress"
    with TestClient(app, base_url="https://testserver") as phone, TestClient(app, base_url="https://testserver") as laptop:
        for client in (phone, laptop):
            assert client.get(url).status_code == 401
            assert client.post(url, json={}).status_code == 401
            assert client.post("/learningcenter/api/learning-chat/login", json={"password": "map-test-family"}).is_success
        assert phone.get(url, headers={"sec-fetch-site": "cross-site"}).status_code == 403
        assert phone.post(url, json={"records": {"other": "correct"}}).status_code == 422
        assert phone.post(url, json={"records": {"p1-01": "oops"}}).status_code == 422
        old = {"records": {"p1-01": "100"}, "reviews": {"p1-01": {"at": 100, "wrong": True}},
               "lastTopic": {"at": 100, "id": "spell"}}
        new = {"records": {"p1-01": "correct", "p1-02": "correct"},
               "reviews": {"p1-01": {"at": 200, "wrong": False}}, "lastTopic": {"at": 200, "id": "mistakes"}}
        with ThreadPoolExecutor(2) as pool:
            uploads = [pool.submit(client.post, url, json=payload) for client, payload in ((phone, old), (laptop, new))]
            assert all(f.result().is_success for f in uploads)
        assert phone.post(url, json=old).json() == new
        assert laptop.get("/api/map-sprint/progress").json() == new
        reopened = {"at": 300, "wrong": True}
        phone.post(url, json={"reviews": {"p1-01": reopened}})
        state = laptop.post(url, json=new).json()
        assert state["reviews"]["p1-01"] == reopened
        assert state["records"]["p1-01"] == "correct"


def test_topic_reset_rejects_old_rounds_and_preserves_other_topics(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from config import config
    from main import app

    monkeypatch.setenv("SQLITE_DATABASE_PATH", str(tmp_path / "reset.sqlite3"))
    monkeypatch.setattr(config, "FAMILY_CHAT_PASSWORD", "map-test-family")
    api = "/learningcenter/api/map-sprint"
    first = BANK["questions"][0]
    other = next(q for q in BANK["questions"] if q["topic"] != first["topic"])
    reset = api + "/topics/" + first["topic"] + "/reset"
    with TestClient(app, base_url="https://testserver") as client:
        assert client.post(reset, json={"round": ""}).status_code == 401
        assert client.post("/learningcenter/api/learning-chat/login", json={"password": "map-test-family"}).is_success
        stale = {"records": {first["id"]: "correct", other["id"]: "correct"},
                 "reviews": {first["id"]: {"at": 100, "wrong": True}}, "lastTopic": {"id": first["topic"], "at": 100}}
        assert client.post(api + "/progress", json=stale).is_success
        assert client.post(reset, json={"round": ""}, headers={"sec-fetch-site": "cross-site"}).status_code == 403
        assert client.post(reset, json={"round": ""}).is_success
        after = client.post(api + "/progress", json=stale).json()
        assert after["records"] == {other["id"]: "correct"} and not after["reviews"] and not after["lastTopic"]
        assert set(after["rounds"]) == {first["topic"]}
        assert client.post(reset, json={"round": ""}).status_code == 409
        fresh = {"records": {first["id"]: "correct"}, "rounds": after["rounds"]}
        assert client.post(api + "/progress", json=fresh).json()["records"] == stale["records"]
        client.cookies.clear()
        assert client.get(api + "/rounds").json() == {"rounds": after["rounds"]}
        assert client.get(api + "/progress").status_code == 401

def test_retired_ids_keep_mastery_and_latest_review_across_upgrades_and_resets(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from api import map_sprint
    from config import config
    from database import database_for_data_root
    from main import app

    monkeypatch.setenv("SQLITE_DATABASE_PATH", str(tmp_path / "map.sqlite3"))
    monkeypatch.setattr(config, "FAMILY_CHAT_PASSWORD", "map-test-family")
    api = "/learningcenter/api/map-sprint"
    old, current = "l5-13", "l5-08"
    before = {"records": {old: "correct", current: "125"},
              "reviews": {old: {"at": 100, "wrong": False}, current: {"at": 125, "wrong": True}},
              "lastTopic": None}
    with TestClient(app, base_url="https://testserver") as client:
        client.post("/learningcenter/api/learning-chat/login", json={"password": "map-test-family"}).raise_for_status()
        with database_for_data_root().transaction() as db:
            map_sprint.write_state(db, before)
        url = api + "/progress"
        merged = client.get(url).json()
        assert merged["records"] == {current: "correct"}
        assert merged["reviews"] == {current: {"at": 125, "wrong": True}}
        replay = {"records": {old: "correct"}, "reviews": {old: {"at": 125, "wrong": False}}}
        assert client.post(url, json=replay).json()["reviews"] == {current: {"at": 125, "wrong": False}}
        client.post(api + "/topics/modifier/reset", json={"round": ""}).raise_for_status()
        cleared = client.post(url, json=replay).json()
        assert cleared["records"] == cleared["reviews"] == {}
        replay["rounds"] = cleared["rounds"]
        restored = client.post(url, json=replay).json()
        assert restored["records"] == {current: "correct"}
        assert restored["reviews"] == {current: {"at": 125, "wrong": False}}


def test_catalog_and_topic_payloads_reassemble_exact_bank(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from main import app

    monkeypatch.setenv("SQLITE_DATABASE_PATH", str(tmp_path / "map-bank.sqlite3"))
    with TestClient(app) as client:
        api = "/learningcenter/api/map-sprint"
        catalog = client.get(api + "/catalog").json()
        assert catalog == client.get("/api/map-sprint/catalog").json()
        assert catalog["topics"] == BANK["topics"]
        assert catalog["questions"] == [
            {k: q[k] for k in ("id", "topic", "alsoFrom") if k in q} for q in BANK["questions"]
        ]
        assert set(catalog) == {"topics", "version", "questions"}
        for topic in catalog["topics"]:
            response = client.get(api + "/bank/" + topic["id"], params={"v": catalog["version"]})
            assert "immutable" in response.headers["cache-control"]
            assert response.json() == [q for q in BANK["questions"] if q["topic"] == topic["id"]]
        assert client.get(api + "/bank/spell?v=stale").status_code == 409
        assert client.get(api + "/bank/missing", params={"v": catalog["version"]}).status_code == 404
        assert client.get(api + "/progress").status_code == 401
        assert "no-store" in client.get(api + "/rounds").headers["cache-control"]
