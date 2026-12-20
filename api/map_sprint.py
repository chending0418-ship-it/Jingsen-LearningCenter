"""Jingsen's shared MAP practice record, merged atomically across family devices."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from database import database_for_data_root
from services import family_chat_session
from services.admin_session_service import is_admin_authenticated


def require_learner(request: Request):
    if not is_admin_authenticated(request):
        family_chat_session.require_family(request)


router = APIRouter(prefix="/api/map-sprint", dependencies=[
    Depends(family_chat_session.same_origin)
])
private = APIRouter(dependencies=[Depends(require_learner)])
STATE_KEY = "map_sprint_jingsen_v1"
Attempt = Annotated[str, StringConstraints(pattern=r"^(correct|[1-9][0-9]{0,12})$")]


class TimedEvent(BaseModel):
    at: int = Field(strict=True, ge=1, le=9_999_999_999_999)


class LastTopic(TimedEvent):
    id: str = Field(max_length=64)


class Review(TimedEvent):
    wrong: bool = Field(strict=True)


Round = Annotated[str, StringConstraints(pattern=r"^(|[0-9a-f]{32})$")]


class ResetRequest(BaseModel):
    round: Round


class Progress(BaseModel):
    rounds: dict[str, Round] = Field(default_factory=dict)
    records: dict[str, Attempt] = Field(default_factory=dict)
    reviews: dict[str, Review] = Field(default_factory=dict)
    lastTopic: LastTopic | None = None


@lru_cache(maxsize=1)
def question_bank():
    path = Path(__file__).resolve().parents[1] / "static/map_sprint/bank.json"
    return json.loads(path.read_text("utf-8"))


@lru_cache(maxsize=1)
def bank_catalog():
    # Progress needs every canonical and retired ID, but no prompts or answers.
    bank = question_bank()
    version = hashlib.sha256(JSONResponse(bank).body).hexdigest()[:20]
    return {
        "version": version,
        "topics": bank["topics"],
        "questions": [{k: q[k] for k in ("id", "topic", "alsoFrom") if k in q}
                      for q in bank["questions"]],
    }


@router.get("/catalog")
def public_catalog():
    # These two responses contain only data from the public static bank.
    # Never put learner state or round tokens in the cacheable responses.
    return JSONResponse(bank_catalog(), headers={"Cache-Control": "public, max-age=300"})


@router.get("/bank/{topic}")
def topic_questions(topic: str, v: str):
    if v != bank_catalog()["version"]:
        raise HTTPException(409, "题库已更新，请刷新页面。")
    rows = [q for q in question_bank()["questions"] if q["topic"] == topic]
    if not rows:
        raise HTTPException(404, "找不到这个考点")
    return JSONResponse(rows, headers={"Cache-Control": "public, max-age=31536000, immutable"})


@lru_cache(maxsize=1)
def legacy_ids():
    return {source["id"]: q["id"] for q in question_bank()["questions"]
            for source in q.get("alsoFrom", []) if source.get("legacy")}


@lru_cache(maxsize=1)
def bank_ids():
    bank = question_bank()
    topics = {q["id"]: q["topic"] for q in bank["questions"]}
    topics.update({old: topics[current] for old, current in legacy_ids().items()})
    return topics, {t["id"] for t in bank["topics"]}


def merge_record(records, question, value):
    old = records.get(question)
    if old == "correct" or (value != "correct" and int(value) <= int(old or 0)):
        return False
    records[question] = value
    return True


def merge_review(reviews, question, event):
    def order(entry):
        return entry["at"], not entry["wrong"]

    if question in reviews and order(event) <= order(reviews[question]):
        return False
    reviews[question] = event
    return True


def canonical_state(state):
    # Preserve the raw pre-upgrade records on disk until their topic is reset.
    records, reviews = state["records"].copy(), state["reviews"].copy()
    for old, question in legacy_ids().items():
        if old in records:
            merge_record(records, question, records.pop(old))
        if old in reviews:
            merge_review(reviews, question, reviews.pop(old))
    return {**state, "records": records, "reviews": reviews}


def read_state(connection):
    row = connection.execute("SELECT value FROM app_state WHERE key=?", (STATE_KEY,)).fetchone()
    return json.loads(row["value"]) if row else {"records": {}, "reviews": {}, "lastTopic": None}


def write_state(db, state):
    db.execute("""INSERT INTO app_state(key,value,updated_at) VALUES(?,?,CURRENT_TIMESTAMP)
                  ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
               (STATE_KEY, json.dumps(state, separators=(",", ":"))))


def reset_topics(db, state, topic_ids):
    questions, _ = bank_ids()
    for question, topic in questions.items():
        if topic in topic_ids:
            state["records"].pop(question, None)
            state["reviews"].pop(question, None)
    if state["lastTopic"] and state["lastTopic"]["id"] in topic_ids:
        state["lastTopic"] = None
    rounds = state.setdefault("rounds", {})
    for topic in topic_ids:
        rounds[topic] = uuid4().hex
    write_state(db, state)


@router.get("/rounds")
def practice_rounds():
    # Guest practice also needs the current round before it can later be imported.
    # These opaque values expose no answers, counts, timestamps or credentials.
    with database_for_data_root().read() as db:
        return {"rounds": read_state(db).get("rounds", {})}


@private.post("/topics/{topic}/reset")
def reset_topic(topic: str, body: ResetRequest):
    if topic not in bank_ids()[1]:
        raise HTTPException(404, "找不到这个考点")
    with database_for_data_root().transaction() as db:
        state = read_state(db)
        if state.get("rounds", {}).get(topic, "") != body.round:
            raise HTTPException(409, "这个考点已在其他设备清零，请查看最新进度")
        reset_topics(db, state, {topic})
    return {"ok": True}


@private.get("/progress")
def progress():
    with database_for_data_root().read() as db:
        return canonical_state(read_state(db))


@private.post("/progress")
def merge_progress(body: Progress):
    questions, topics = bank_ids()
    if ((body.records.keys() | body.reviews.keys()) - questions.keys()
            or (body.lastTopic and body.lastTopic.id not in topics | {"mistakes"})):
        raise HTTPException(422, "进度包含未知题目或考点")

    with database_for_data_root().transaction() as db:
        state = read_state(db)
        rounds = state.get("rounds", {})

        def current(topic):
            return body.rounds.get(topic, "") == rounds.get(topic, "")

        changed = False
        for question, value in body.records.items():
            if not current(questions[question]):
                continue
            question = legacy_ids().get(question, question)
            changed |= merge_record(state["records"], question, value)
        for question, review in body.reviews.items():
            if not current(questions[question]):
                continue
            question = legacy_ids().get(question, question)
            changed |= merge_review(state["reviews"], question, review.model_dump())
        last = state["lastTopic"]
        if body.lastTopic and current(body.lastTopic.id) and (not last or (body.lastTopic.at, body.lastTopic.id) > (last["at"], last["id"])):
            state["lastTopic"] = body.lastTopic.model_dump()
            changed = True
        if changed:
            write_state(db, state)
    return canonical_state(state)


router.include_router(private)
