"""刷题与好友 PK：随机抽题、同题对战、计时排名。"""
from __future__ import annotations

import json
import random
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import (
    Course, CourseDiscipline, Lesson, QuizQuestion, QuizRoom, QuizRoomPlayer, User,
)
from ..services import gamify
from .deps import current_user, get_db

router = APIRouter(prefix="/api/battle", tags=["刷题与PK"])

TOPIC_LABEL = {"all": "综合刷题", "discipline": "", "course": ""}


class CreateIn(BaseModel):
    topic_kind: str = Field(default="all", pattern="^(all|discipline|course)$")
    topic_ref: str = ""
    count: int = Field(default=5, ge=3, le=100)
    time_limit: int = Field(default=0, ge=0, le=30)  # 分钟，0=不限时


class SubmitIn(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)
    seconds: int = Field(default=0, ge=0, le=3600)


def _topic_label(kind: str, ref: str, db: Session) -> str:
    if kind == "discipline":
        return f"{ref}刷题"
    if kind == "course":
        c = db.scalar(select(Course).where(Course.code == ref))
        return c.title if c else "课程刷题"
    return "综合刷题"


def _pick(db: Session, kind: str, ref: str, count: int) -> list[int]:
    stmt = (select(QuizQuestion.id).distinct()
            .join(Lesson, Lesson.id == QuizQuestion.lesson_id)
            .join(Course, Course.id == Lesson.course_id))
    if kind == "course":
        stmt = stmt.where(Course.code == ref)
    elif kind == "discipline":
        stmt = (stmt.join(CourseDiscipline, CourseDiscipline.course_id == Course.id)
                .where(CourseDiscipline.discipline == ref))
    ids = [r[0] for r in db.execute(stmt).all()]
    random.shuffle(ids)
    return ids[:count]


def _new_code(db: Session) -> str:
    while True:
        code = secrets.token_hex(3).upper()
        if not db.scalar(select(QuizRoom).where(QuizRoom.code == code)):
            return code


def _questions_payload(db: Session, room: QuizRoom) -> list[dict]:
    ids = json.loads(room.question_ids)
    rows = {q.id: q for q in db.scalars(
        select(QuizQuestion).where(QuizQuestion.id.in_(ids))).all()}
    out = []
    for qid in ids:
        q = rows.get(qid)
        if q:
            out.append({"id": q.id, "stem": q.stem,
                        "options": json.loads(q.options)})
    return out


def _players(db: Session, room: QuizRoom) -> list[dict]:
    rows = db.scalars(select(QuizRoomPlayer).where(QuizRoomPlayer.room_id == room.id)
                      .order_by(QuizRoomPlayer.id)).all()
    users = {u.id: u for u in db.scalars(select(User)).all()}
    return [{"user_id": p.user_id, "name": users[p.user_id].real_name if p.user_id in users else "",
             "score": p.score, "total": p.total,
             "pct": round(p.score / max(1, p.total) * 100),
             "seconds": p.seconds,
             "done": bool(p.done)} for p in rows]


def _room_view(db: Session, room: QuizRoom, user: User) -> dict:
    players = _players(db, room)
    me = next((p for p in players if p["user_id"] == user.id), None)
    return {
        "code": room.code, "status": room.status, "count": room.count,
        "time_limit": room.time_limit,
        "topic": _topic_label(room.topic_kind, room.topic_ref or "", db),
        "creator_id": room.creator_id, "players": players, "me": me,
        "questions": _questions_payload(db, room),
        "is_solo": len(players) == 1,
    }


@router.post("/rooms", status_code=201)
def create_room(body: CreateIn, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    ids = _pick(db, body.topic_kind, body.topic_ref, body.count)
    if not ids:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "该范围暂时没有题目")
    room = QuizRoom(code=_new_code(db), creator_id=user.id,
                    topic_kind=body.topic_kind, topic_ref=body.topic_ref or None,
                    question_ids=json.dumps(ids), count=len(ids),
                    time_limit=body.time_limit, status="waiting")
    db.add(room)
    db.flush()
    db.add(QuizRoomPlayer(room_id=room.id, user_id=user.id, total=len(ids)))
    db.commit()
    return _room_view(db, room, user)


@router.get("/rooms/{code}")
def get_room(code: str, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    room = db.scalar(select(QuizRoom).where(QuizRoom.code == code.upper()))
    if not room:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "房间不存在")
    return _room_view(db, room, user)


@router.post("/rooms/{code}/join")
def join_room(code: str, user: User = Depends(current_user),
              db: Session = Depends(get_db)):
    room = db.scalar(select(QuizRoom).where(QuizRoom.code == code.upper()))
    if not room:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "房间不存在")
    if room.status == "done":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "这场 PK 已经结束")
    exist = db.scalar(select(QuizRoomPlayer).where(
        QuizRoomPlayer.room_id == room.id, QuizRoomPlayer.user_id == user.id))
    if exist:
        return _room_view(db, room, user)
    players = _players(db, room)
    if len(players) >= 2:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "房间已满（最多 2 人）")
    db.add(QuizRoomPlayer(room_id=room.id, user_id=user.id, total=room.count))
    db.commit()
    return _room_view(db, room, user)


@router.post("/rooms/{code}/submit")
def submit_room(code: str, body: SubmitIn, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    room = db.scalar(select(QuizRoom).where(QuizRoom.code == code.upper()))
    if not room:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "房间不存在")
    player = db.scalar(select(QuizRoomPlayer).where(
        QuizRoomPlayer.room_id == room.id, QuizRoomPlayer.user_id == user.id))
    if not player:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "先加入房间")
    if player.done:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "你已经交卷了")

    qs = [q for q in db.scalars(select(QuizQuestion)
                                .where(QuizQuestion.id.in_(json.loads(room.question_ids)))).all()]
    by_id = {q.id: q for q in qs}
    score, details = 0, []
    for qid in json.loads(room.question_ids):
        q = by_id.get(qid)
        if not q:
            continue
        picked = body.answers.get(str(qid))
        correct = int(q.answer)
        ok = picked is not None and int(picked) == correct
        score += 1 if ok else 0
        details.append({"id": q.id, "correct": ok, "answer": correct,
                        "picked": picked, "explanation": q.explanation})
    player.answers = json.dumps(body.answers)
    player.score = score
    player.total = len([x for x in json.loads(room.question_ids) if x in by_id])
    player.seconds = body.seconds
    player.done = 1
    db.flush()

    gained = gamify.award(db, user, 10, "参与刷题/PK", "battle")
    players = _players(db, room)
    all_done = all(p["done"] for p in players)
    ranked = sorted(players, key=lambda p: (-p["score"], p["seconds"]))
    winner = None
    if all_done and room.status != "done":
        room.status = "done"
        if len(ranked) >= 2 and ranked[0]["score"] > ranked[1]["score"]:
            winner = ranked[0]["user_id"]
            wu = db.get(User, winner)
            if wu:
                gamify.award(db, wu, 15, "PK 获胜奖励", "battle")
    elif len(players) == 1:
        room.status = "done"
    db.commit()

    return {"room": _room_view(db, room, user), "score": score,
            "total": player.total, "correct": score, "details": details,
            "rank": [{"name": p["name"], "score": p["score"], "pct": p["pct"],
                      "seconds": p["seconds"]}
                     for p in ranked],
            "winner": winner, "points_gained": 10,
            "points": gained["points"], "streak": gained["streak"]}


@router.get("/history")
def history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(QuizRoomPlayer, QuizRoom)
                      .join(QuizRoom, QuizRoom.id == QuizRoomPlayer.room_id)
                      .where(QuizRoomPlayer.user_id == user.id)
                      .order_by(QuizRoomPlayer.id.desc()).limit(10)).all()
    users = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    out = []
    for p, room in rows:
        opponents = db.scalars(select(QuizRoomPlayer).where(
            QuizRoomPlayer.room_id == room.id,
            QuizRoomPlayer.user_id != user.id)).all()
        out.append({
            "code": room.code, "status": room.status,
            "topic": _topic_label(room.topic_kind, room.topic_ref or "", db),
            "my_score": p.score, "total": p.total, "done": bool(p.done),
            "seconds": p.seconds,
            "opponents": [{"name": users.get(o.user_id, ""), "score": o.score,
                           "done": bool(o.done)} for o in opponents],
        })
    return {"items": out}

class OneIn(BaseModel):
    qid: int
    pick: int
    seconds: int = Field(default=0, ge=0, le=600)


@router.post("/rooms/{code}/answer")
def answer_one(code: str, body: OneIn, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    room = db.scalar(select(QuizRoom).where(QuizRoom.code == code.upper()))
    if not room:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "房间不存在")
    player = db.scalar(select(QuizRoomPlayer).where(
        QuizRoomPlayer.room_id == room.id, QuizRoomPlayer.user_id == user.id))
    if not player:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "先加入房间")
    if player.done:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "你已经交卷了")
    ids = json.loads(room.question_ids)
    if body.qid not in ids:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "题目不属于本房间")
    q = db.get(QuizQuestion, body.qid)
    correct = int(q.answer)
    ok = int(body.pick) == correct
    saved = json.loads(player.answers or "{}")
    if str(body.qid) in saved:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "本题已作答，不能修改")
    saved[str(body.qid)] = body.pick
    player.answers = json.dumps(saved)
    db.commit()
    return {"correct": ok, "answer": correct, "explanation": q.explanation,
            "answered": len(saved), "total": len(ids)}