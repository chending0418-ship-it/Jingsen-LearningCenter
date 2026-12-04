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
    for question in BANK["questions"]:
        source, number = question["id"].rsplit("-", 1)
        assert int(number) == question["n"]
        by_source[source].append(question["n"])
        assert question["page"] <= question.get("endPage", question["page"])
        if source.startswith("l"):
            assert (ASSETS / "original" / (question["id"] + ".webp")).is_file()
    expected = {"p1": 43, "p2": 43, "l12": 27, "l12-hw": 16, "l34": 48, "l5": 49, "l6": 49}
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
