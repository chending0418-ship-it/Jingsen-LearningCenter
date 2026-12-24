import json
from datetime import date

from fastapi.testclient import TestClient

import services.learning_todo_service as todo_service_module
from config import config
from main import app
from services.learning_todo_service import LearningTodoService


def test_memory_curve_task_uses_eight_calendar_days_and_stops(tmp_path, monkeypatch):
    service = LearningTodoService(
        data_dir=str(tmp_path / "data" / "learning-todo"),
        today_provider=lambda: date(2028, 2, 28),
    )
    monkeypatch.setattr(todo_service_module, "_learning_todo_service", service)
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "todo-test-password")

    with TestClient(app) as client:
        assert client.post("/api/admin/session", json={"password": "todo-test-password"}).status_code == 200
        payload = {
            "title": "单词复习",
            "subject_id": "sub_english",
            "planned_date": "2028-02-28",
            "repeat": "memory_curve",
        }
        created = client.post("/api/admin/todo/tasks", json=payload)
        assert created.status_code == 201
        assert created.json()["repeat"] == "memory_curve"

        response = client.get("/api/admin/todo/tasks")
        assert response.status_code == 200
        tasks = response.json()["tasks"]
        assert [task["planned_date"] for task in tasks] == [
            "2028-02-28", "2028-02-29", "2028-03-02",
            "2028-03-05", "2028-03-13", "2028-03-20", "2028-03-28", "2028-04-12",
        ]
        days = [1, 2, 4, 7, 15, 22, 30, 45]
        assert [task["memory_curve_day"] for task in tasks] == days
        assert len({task["id"] for task in tasks}) == len(days)
        assert all(task["template_id"] == created.json()["template_id"] for task in tasks)

        today = client.get("/api/todo/today").json()["today_pending_tasks"]
        assert [task["id"] for task in today] == [tasks[0]["id"]]
        assert client.post(f"/api/todo/tasks/{tasks[0]['id']}/complete").status_code == 200
        reloaded = client.get("/api/admin/todo/tasks").json()["tasks"]
        assert [task["id"] for task in reloaded] == [task["id"] for task in tasks]
        assert [task["id"] for task in reloaded if task["completed_at"]] == [tasks[0]["id"]]

        service.today_provider = lambda: date(2028, 3, 20)
        today = client.get("/api/todo/today").json()
        assert [task["memory_curve_day"] for task in today["overdue_tasks"]] == [2, 4, 7, 15]
        review = today["today_pending_tasks"][0]
        assert review["memory_curve_day"] == 22
        assert "template_id" not in review and "occurrence_key" not in review
        done = client.post(f"/api/todo/tasks/{review['id']}/complete?return_today=true").json()
        assert done["today_completed_tasks"][0]["memory_curve_day"] == 22
        stream = client.get("/api/admin/todo/dashboard", headers={"Accept": "application/x-ndjson"})
        preview, full = map(json.loads, stream.content.splitlines())
        assert [task["memory_curve_day"] for task in full["tasks"]] == days
        assert [task["memory_curve_day"] for task in preview["tasks"]] == [2, 4, 7, 15, 22]

        schedule = {key: value for key, value in payload.items() if key not in {"subject_id", "planned_date"}}
        schedule["event_date"] = payload["planned_date"]
        assert client.post("/api/admin/todo/family-schedule/events", json=schedule).status_code == 422


def test_admin_session_protects_todo_admin_api_and_public_child_api_stays_open(tmp_path, monkeypatch):
    service = LearningTodoService(
        data_dir=str(tmp_path / "data" / "learning-todo"),
        today_provider=lambda: date(2026, 7, 28),
    )
    monkeypatch.setattr(todo_service_module, "_learning_todo_service", service)
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "0418")
    monkeypatch.setattr(config, "ADMIN_SESSION_SECRET", "test-session-secret")

    with TestClient(app) as client:
        assert client.get("/api/admin/todo/overview").status_code == 401
        assert client.post("/api/admin/todo/points/spend", json={"points": 1, "purpose": "未登录"}).status_code == 401
        assert client.post("/api/admin/session", json={"password": "wrong"}).status_code == 401

        login = client.post("/api/admin/session", json={"password": "0418"})
        assert login.status_code == 200
        assert login.json()["authenticated"] is True

        created = client.post(
            "/api/admin/todo/tasks",
            json={
                "title": "API 测试任务",
                "subject_id": "sub_english",
                "planned_date": "2026-07-28",
                "reward_goal": "独立检查答案并订正",
                "reward_points": 5,
                "repeat": "once",
            },
        )
        assert created.status_code == 201
        task_id = created.json()["id"]

        public_today = client.get("/api/todo/today")
        assert public_today.status_code == 200
        assert [task["id"] for task in public_today.json()["today_pending_tasks"]] == [task_id]
        assert public_today.json()["reward"]["next_points"] == 1
        assert "parent_note" not in public_today.json()["today_pending_tasks"][0]
        assert "history" not in public_today.json()["today_pending_tasks"][0]
        assert "memory_curve_day" not in public_today.json()["today_pending_tasks"][0]
        assert public_today.json()["today_pending_tasks"][0]["reward_goal"] == "独立检查答案并订正"
        assert public_today.json()["today_pending_tasks"][0]["reward_points"] == 5

        completed = client.post(f"/api/todo/tasks/{task_id}/complete", json={})
        assert completed.status_code == 200
        assert completed.json()["completed_local_date"] == "2026-07-28"

        confirmed = client.post(f"/api/admin/todo/tasks/{task_id}/reward/confirm", json={})
        assert confirmed.status_code == 200
        assert confirmed.json()["reward_awarded_points"] == 5

        reward = client.get("/api/todo/reward")
        assert reward.status_code == 200
        assert reward.json()["total_points"] == 6
        assert reward.json()["completion_points"] == 1
        assert reward.json()["task_reward_points"] == 5
        assert reward.json()["today_points"] == 1
        assert reward.json()["current_streak"] == 1
        assert reward.json()["earned_points"] == 6
        assert reward.json()["spent_points"] == 0
        assert reward.json()["available_points"] == 6

        spent = client.post(
            "/api/admin/todo/points/spend",
            json={"points": 2, "purpose": "兑换额外阅读时间"},
        )
        assert spent.status_code == 201
        assert spent.json()["account"]["available_points"] == 4
        assert spent.json()["account"]["spent_points"] == 2

        account = client.get("/api/admin/todo/points")
        assert account.status_code == 200
        assert account.json()["transactions"][0]["purpose"] == "兑换额外阅读时间"

        public_after_spend = client.get("/api/todo/reward")
        assert public_after_spend.json()["total_points"] == 4
        assert public_after_spend.json()["earned_points"] == 6
        assert public_after_spend.json()["spent_points"] == 2
        assert "transactions" not in public_after_spend.json()
        assert client.post(
            "/api/admin/todo/points/spend",
            json={"points": 5, "purpose": "超额支出"},
        ).status_code == 400

        correction = client.post(
            "/api/admin/todo/points/correct",
            json={
                "effective_date": "2026-07-27",
                "points": 0,
                "purpose": "修正昨天的误操作",
                "streak_action": "preserve",
            },
        )
        assert correction.status_code == 201
        assert correction.json()["impact"]["completion_points"] == 2
        assert correction.json()["account"]["current_streak"] == 2
        assert correction.json()["account"]["available_points"] == 6
        assert correction.json()["account"]["correction_points"] == 0
        assert correction.json()["account"]["transactions"][0]["type"] == "correction"

        empty_correction = client.post(
            "/api/admin/todo/points/correct",
            json={
                "effective_date": "2026-07-27",
                "points": 0,
                "purpose": "没有实际变化",
                "streak_action": "none",
            },
        )
        assert empty_correction.status_code == 422

        prefixed = client.get("/learningcenter/api/admin/todo/overview")
        assert prefixed.status_code == 200
        assert prefixed.json()["completed"] == 1

        assert client.delete("/api/admin/session").status_code == 200
        assert client.get("/api/admin/todo/overview").status_code == 401


def test_family_schedule_is_private_and_shared_access_is_read_only(tmp_path, monkeypatch):
    service = LearningTodoService(data_dir=str(tmp_path), today_provider=lambda: date(2026, 11, 11))
    monkeypatch.setattr(todo_service_module, "_learning_todo_service", service)
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "test-password")
    monkeypatch.setattr(config, "ADMIN_SESSION_SECRET", "test-session-secret")

    admin_api = "/api/admin/todo/family-schedule"
    reader_api = "/learningcenter/api/todo/family-schedule"
    admin_page = "/admin/learningcenter/todo/family-schedule"
    event = {
        "title": "棒球训练",
        "event_date": "2026-11-12",
        "start_time": "17:30",
        "location": "球场",
        "label": "运动",
    }

    with TestClient(app, base_url="https://testserver") as parent, TestClient(app, base_url="https://testserver") as child:
        assert child.get("/learningcenter/todo/family-schedule").status_code == 200
        assert child.get(admin_page, follow_redirects=False).status_code == 303
        assert child.get(reader_api).status_code == 401
        assert child.post(admin_api + "/events", json=event).status_code == 401
        assert parent.post("/api/admin/session", json={"password": "test-password"}).status_code == 200
        assert parent.get(admin_page).status_code == 200
        assert parent.post(admin_api + "/events", json={**event, "start_time": "25:00"}).status_code == 422
        assert parent.post(admin_api + "/events", json={**event, "title": " "}).status_code == 422
        created = parent.post(admin_api + "/events", json=event)
        assert created.status_code == 201
        event_id = created.json()["id"]
        assert parent.get(admin_api).json()["share_enabled"] is False
        assert child.get(reader_api).status_code == 401

        token = parent.post(admin_api + "/share").json()["token"]
        assert child.post(reader_api + "/access", json={"token": "a" * 43}).status_code == 401
        access = child.post(reader_api + "/access", json={"token": token})
        assert access.status_code == 200
        assert "HttpOnly" in access.headers["set-cookie"]
        assert "Secure" in access.headers["set-cookie"]
        assert "SameSite=strict" in access.headers["set-cookie"]

        schedule = child.get(reader_api)
        assert schedule.status_code == 200
        assert schedule.headers["cache-control"] == "private, no-store"
        assert schedule.json() == {
            "today": "2026-11-11", "start": "2026-11-09", "end": "2026-11-15",
            "timezone": service.timezone_name, "events": [{**event, "id": event_id, "end_time": None}],
        }
        assert child.get(reader_api, headers={"Origin": "https://another-site.example"}).status_code == 403
        assert child.get(reader_api, params={"start": "2026-11-16"}).json()["events"] == []
        assert child.put(f"{admin_api}/events/{event_id}", json=event).status_code == 401

        changed = {**event, "title": "球队集合", "label": "棒球队", "start_time": None}
        assert parent.put(f"{admin_api}/events/{event_id}", json=changed).json()["label"] == "棒球队"
        assert child.get(reader_api).json()["events"] == [{**changed, "id": event_id, "end_time": None}]
        new_token = parent.post(admin_api + "/share").json()["token"]
        assert child.get(reader_api).status_code == 401
        assert child.post(reader_api + "/access", json={"token": token}).status_code == 401
        assert child.post(reader_api + "/access", json={"token": new_token}).status_code == 200
        assert parent.delete(f"{admin_api}/events/{event_id}").status_code == 204
        assert child.get(reader_api).json()["events"] == []
        assert parent.delete(admin_api + "/share").status_code == 204
        assert child.get(reader_api).status_code == 401
        assert child.post(reader_api + "/access", json={"token": new_token}).status_code == 401



def test_family_schedule_recurrence_times_and_labels(tmp_path, monkeypatch):
    service = LearningTodoService(data_dir=str(tmp_path), today_provider=lambda: date(2026, 11, 11))
    monkeypatch.setattr(todo_service_module, "_learning_todo_service", service)
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "test-password")

    api = "/api/admin/todo/family-schedule"
    with TestClient(app, base_url="https://testserver") as parent, TestClient(app, base_url="https://testserver") as child:
        assert parent.post("/api/admin/session", json={"password": "test-password"}).status_code == 200
        weekly = {
            "title": "练球", "label": "球队", "event_date": "2026-11-11",
            "start_time": "18:00", "end_time": "19:00",
            "repeat": "weekly", "repeat_weekdays": [1, 5], "end_date": "2026-11-20",
        }
        for update in (
            {"end_time": "17:00"}, {"end_time": "18:00"}, {"start_time": None}, {"repeat_weekdays": []},
            {"end_date": "2026-11-10"},
        ):
            assert parent.post(api + "/events", json={**weekly, **update}).status_code == 422
        assert parent.post(api + "/events", json={**weekly, "end_date": "2026-11-12"}).status_code == 400
        response = parent.post(api + "/events", json=weekly)
        assert response.status_code == 201
        series = response.json()
        assert series["first_occurrence_date"] == "2026-11-13"
        week = parent.get(api, params={"start": "2026-11-16"}).json()
        assert week["labels"] == ["球队"]
        assert [item["event_date"] for item in week["events"]] == ["2026-11-16", "2026-11-20"]
        assert all(item["series_start_date"] == "2026-11-11" for item in week["events"])

        reader = "/api/todo/family-schedule"
        token = parent.post(api + "/share").json()["token"]
        assert child.post(reader + "/access", json={"token": token}).status_code == 200
        view = child.get(reader, params={"start": "2026-11-16"}).json()
        assert "labels" not in view
        assert "series_start_date" not in view["events"][0]
        assert all(item["end_time"] == "19:00" for item in view["events"])
        assert child.get(reader, params={"start": "2026-11-23"}).json()["events"] == []

        series_api = api + "/events/" + series["id"]
        response = parent.put(series_api, json={**weekly, "title": "接球练习", "end_time": "19:30"})
        assert response.status_code == 200
        assert child.get(reader, params={"start": "2026-11-16"}).json()["events"][0]["end_time"] == "19:30"
        assert parent.delete(series_api).status_code == 204
        assert child.get(reader, params={"start": "2026-11-16"}).json()["events"] == []
        assert parent.get(api).json()["labels"] == ["球队"]

        daily = {"title": "阅读", "event_date": "2026-11-15", "repeat": "daily", "end_date": "2026-11-17"}
        assert parent.post(api + "/events", json=daily).status_code == 201
        days = child.get(reader, params={"start": "2026-11-16"}).json()["events"]
        assert [item["event_date"] for item in days] == ["2026-11-16", "2026-11-17"]
        assert all(item["start_time"] is None and item["end_time"] is None for item in days)
        assert parent.get(api).json()["labels"] == ["其他", "球队"]


def test_dashboard_and_inline_completion_keep_public_and_private_data_separate(tmp_path, monkeypatch):
    service = LearningTodoService(data_dir=str(tmp_path), today_provider=lambda: date(2026, 7, 28))
    monkeypatch.setattr(todo_service_module, "_learning_todo_service", service)
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "todo-test-password")
    task = service.create_task({
        "title": "每日复习", "subject_id": "sub_reading", "planned_date": "2026-07-27",
        "parent_note": "仅家长可见", "repeat": "daily", "end_date": "2026-09-01",
    })
    service.save_report("week", "2026-07-27", "本周")
    service.save_report("month", "2026-07", "本月")
    with TestClient(app) as client:
        path = "/learningcenter/api/admin/todo/dashboard"
        assert client.get(path).status_code == 401
        for action in ("complete", "undo-completion"):
            result = client.post(f"/learningcenter/api/todo/tasks/{task['id']}/{action}?return_today=true")
            assert result.status_code == 200
            assert result.json() == client.get("/api/todo/today").json()
            assert ("仅家长可见" not in result.text and "template_id" not in result.text
                    and "history" not in result.text and "transactions" not in result.text)
            group = "today_completed_tasks" if action == "complete" else "overdue_tasks"
            assert result.json()[group][0]["id"] == task["id"]
        legacy = client.post(f"/api/todo/tasks/{task['id']}/complete").json()
        assert legacy["id"] == task["id"] and "parent_note" not in legacy and "history" not in legacy

        assert client.post("/api/admin/session", json={"password": "todo-test-password"}).status_code == 200
        result = client.get(path, headers={"Accept-Encoding": "gzip"})
        assert result.headers["content-encoding"] == "gzip"
        assert "no-store" in result.headers["cache-control"]
        dashboard = result.json()
        plain = client.get(path, headers={"Accept-Encoding": "gzip;q=0, identity"})
        assert "content-encoding" not in plain.headers and plain.json() == dashboard
        assert dashboard["comments"] == {"week": "本周", "month": "本月"}
        assert dashboard["points"] == service.points_account()
        assert dashboard["subjects"] == service.list_subjects()
        assert dashboard["backups"] == service.list_backups()
        tasks = service.list_tasks()
        assert len(dashboard["tasks"]) == len(tasks)
        for item, full in zip(dashboard["tasks"], tasks):
            assert "history" not in item
            assert item["parent_note"] == "仅家长可见" and item["end_date"] == "2026-09-01"
            assert item == {key: full[key] for key in item}


def test_dashboard_stream_is_one_authenticated_snapshot_with_carryover(tmp_path, monkeypatch):
    from unittest.mock import Mock
    from api import todo

    monkeypatch.setenv("SQLITE_DATABASE_PATH", str(tmp_path / "todo.sqlite3"))
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "todo-test-password")
    rows = [
        {"title": "上周已完成", "planned_date": "2026-07-01", "completed_local_date": "2026-07-27"},
        {"title": "上周未完成", "planned_date": "2026-07-01"},
        {"title": "本周补做", "planned_date": "2026-07-12", "completed_local_date": "2026-07-28"},
        {"title": "本周一", "planned_date": "2026-07-27"},
        {"title": "周日", "planned_date": "2026-08-02", "parent_note": "private\n" * 1000},
        {"title": "下周", "planned_date": "2026-08-03"},
    ]
    snapshot = dict(server_date="2026-07-28", tasks=rows, subjects=[], points={}, comments={}, backups=[])
    service = Mock()
    service.admin_dashboard.return_value = snapshot
    monkeypatch.setattr(todo, "_service", lambda: service)
    with TestClient(app) as client:
        url = "/api/admin/todo/dashboard"
        headers = {"Accept": "application/x-ndjson"}
        assert client.get(url, headers=headers).status_code == 401
        service.admin_dashboard.assert_not_called()
        client.post("/api/admin/session", json={"password": "todo-test-password"}).raise_for_status()
        for encoding in ("gzip", "identity"):
            service.reset_mock()
            res = client.get(url, headers={**headers, "Accept-Encoding": encoding})
            service.admin_dashboard.assert_called_once_with()
            assert res.headers["cache-control"] == "private, no-store"
            assert res.headers.get("content-encoding", "identity") == encoding
            preview, complete = map(json.loads, res.content.splitlines())
            assert complete == snapshot
            assert [t["title"] for t in preview["tasks"]] == [t["title"] for t in rows[1:5]]
            assert "parent_note" not in preview["tasks"][-1]
        assert client.get(url).json() == snapshot
