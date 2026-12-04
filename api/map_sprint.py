"""Jingsen's shared MAP practice record, merged atomically across family devices."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints

from database import database_for_data_root
from services import family_chat_session
from services.admin_session_service import is_admin_authenticated


def require_learner(request: Request):
    if not is_admin_authenticated(request):
        family_chat_session.require_family(request)


router = APIRouter(prefix="/api/map-sprint", dependencies=[
    Depends(family_chat_session.same_origin), Depends(require_learner)
])
STATE_KEY = "map_sprint_jingsen_v1"
Attempt = Annotated[str, StringConstraints(pattern=r"^(correct|[1-9][0-9]{0,12})$")]


class TimedEvent(BaseModel):
    at: int = Field(strict=True, ge=1, le=9_999_999_999_999)


class LastTopic(TimedEvent):
    id: str = Field(max_length=64)


class Review(TimedEvent):
    wrong: bool = Field(strict=True)


class Progress(BaseModel):
    records: dict[str, Attempt] = Field(default_factory=dict)
    reviews: dict[str, Review] = Field(default_factory=dict)
    lastTopic: LastTopic | None = None


@lru_cache(maxsize=1)
def bank_ids():
    bank = json.loads((Path(__file__).resolve().parents[1] / "static/map_sprint/bank.json").read_text("utf-8"))
    return {q["id"] for q in bank["questions"]}, {t["id"] for t in bank["topics"]}


def read_state(connection):
    row = connection.execute("SELECT value FROM app_state WHERE key=?", (STATE_KEY,)).fetchone()
    return json.loads(row["value"]) if row else {"records": {}, "reviews": {}, "lastTopic": None}


@router.get("/progress")
def progress():
    with database_for_data_root().read() as db:
        return read_state(db)


@router.post("/progress")
def merge_progress(body: Progress):
    questions, topics = bank_ids()
    if ((body.records.keys() | body.reviews.keys()) - questions
            or (body.lastTopic and body.lastTopic.id not in topics | {"mistakes"})):
        raise HTTPException(422, "进度包含未知题目或考点")

    with database_for_data_root().transaction() as db:
        state = read_state(db)
        changed = False
        for question, value in body.records.items():
            old = state["records"].get(question)
            if old != "correct" and (value == "correct" or int(value) > int(old or 0)):
                state["records"][question] = value
                changed = True
        # Mastery is permanent. A later mistake can reopen an already mastered question.
        for question, review in body.reviews.items():
            previous = state["reviews"].get(question)
            if not previous or (review.at, not review.wrong) > (previous["at"], not previous["wrong"]):
                state["reviews"][question] = review.model_dump()
                changed = True
        last = state["lastTopic"]
        if body.lastTopic and (not last or (body.lastTopic.at, body.lastTopic.id) > (last["at"], last["id"])):
            state["lastTopic"] = body.lastTopic.model_dump()
            changed = True
        if changed:
            db.execute("""INSERT INTO app_state(key,value,updated_at) VALUES(?,?,CURRENT_TIMESTAMP)
                          ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
                       (STATE_KEY, json.dumps(state, separators=(",", ":"))))
    return state
