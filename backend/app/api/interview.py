"""AI 面试接口：开始、作答（含追问）、报告、历史。"""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import InterviewSession, InterviewTurn, Job, User
from ..services import interview as svc
from .deps import current_user, get_db

router = APIRouter(prefix="/api/interview", tags=["AI 面试"])


class StartIn(BaseModel):
    job_id: int | None = None
    direction: str = ""


class AnswerIn(BaseModel):
    answer: str = Field(default="", max_length=4000)
    passed: int | None = None
    total: int = 0


def _own(sid: int, user: User, db: Session) -> InterviewSession:
    s = db.get(InterviewSession, sid)
    if not s or s.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "面试记录不存在")
    return s


def _state(db: Session, s: InterviewSession) -> dict:
    plan = json.loads(s.planned or "[]")
    tur = db.scalars(select(InterviewTurn).where(InterviewTurn.session_id == s.id)
                     .order_by(InterviewTurn.id)).all()
    pending = next((t for t in tur if t.is_followup and t.answer is None), None)
    if pending:
        return {"type": "followup", "session_id": s.id, "title": s.title,
                "question": {"idx": s.cur + 1, "total": len(plan),
                             "cat": "追问", "q": pending.question},
                "progress": {"answered": s.cur, "total": len(plan)}}
    if s.status == "done":
        return {"type": "done", "session_id": s.id, "title": s.title,
                "report": json.loads(s.report or "{}"), "score": s.score}
    return {"type": "question", "session_id": s.id, "title": s.title,
            "question": svc.public_question(plan, s.cur, len(plan)),
            "progress": {"answered": s.cur, "total": len(plan)}}


@router.get("/options")
def options(user: User = Depends(current_user), db: Session = Depends(get_db)):
    jobs = db.scalars(select(Job).where(Job.status == "open").order_by(Job.id)).all()
    rows = db.scalars(select(InterviewSession)
                      .where(InterviewSession.user_id == user.id)
                      .order_by(InterviewSession.id.desc()).limit(5)).all()
    return {"directed": svc.DIRECTIONS,
            "jobs": [{"id": j.id, "title": j.title, "company": j.company} for j in jobs],
            "history": [{"id": s.id, "title": s.title, "status": s.status,
                         "score": s.score, "date": str(s.created_at)[:10]} for s in rows]}


@router.post("/start", status_code=201)
def start(body: StartIn, user: User = Depends(current_user),
          db: Session = Depends(get_db)):
    if body.job_id is not None and not db.get(Job, body.job_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位不存在")
    s = svc.start(db, user, body.job_id, body.direction)
    return _state(db, s)


@router.get("/model-status")
def model_status(user: User = Depends(current_user)):
    from ..services import llm
    return llm.status()


@router.get("/{sid}")
def get_session(sid: int, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    return _state(db, _own(sid, user, db))


@router.post("/{sid}/answer")
def answer(sid: int, body: AnswerIn, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    s = _own(sid, user, db)
    if s.status == "done":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "这场面试已经结束")
    plan = json.loads(s.planned or "[]")
    tur = db.scalars(select(InterviewTurn).where(InterviewTurn.session_id == s.id)
                     .order_by(InterviewTurn.id)).all()
    pending = next((t for t in tur if t.is_followup and t.answer is None), None)
    feedback = None

    if pending:
        pending.answer = body.answer
        pending.score = 0
        s.cur += 1
    else:
        q = plan[s.cur]
        if ("code" in q or "lab" in q) and body.passed is not None:
            total = max(1, body.total or 1)
            score = round(100 * max(0, min(total, body.passed)) / total)
            fb = (f"测试通过 {body.passed}/{total}" if "code" in q
                  else f"实操材料 AI 评分 {body.passed}/{total}")
        else:
            score, fb, _ = svc.grade(body.answer, q["points"])
        turn = InterviewTurn(session_id=s.id, order=s.cur + 1, category=q["cat"],
                             question=q["q"], answer=body.answer, score=score,
                             feedback=fb, is_followup=0)
        db.add(turn)
        db.flush()
        feedback = {"score": score, "feedback": fb}
        already = any(t.is_followup and t.order == s.cur + 1 for t in tur)
        fu = svc.followup_for(body.answer, q, already)
        if fu:
            db.add(InterviewTurn(session_id=s.id, order=s.cur + 1, category="追问",
                                 question=fu, is_followup=1))
            db.commit()
            return {"type": "followup", "feedback": feedback,
                    "session_id": s.id,
                    "question": {"idx": s.cur + 1, "total": len(plan),
                                 "cat": "追问", "q": fu},
                    "progress": {"answered": s.cur, "total": len(plan)}}
        s.cur += 1

    if s.cur >= len(plan):
        rep = svc.report(db, s, user)
        s.status = "done"
        s.score = rep["score"]
        s.report = json.dumps(rep, ensure_ascii=False)
        db.commit()
        return {"type": "done", "feedback": feedback, "report": rep,
                "session_id": s.id, "score": rep["score"]}
    db.commit()
    return {"type": "question", "feedback": feedback, "session_id": s.id,
            "question": svc.public_question(plan, s.cur, len(plan)),
            "progress": {"answered": s.cur, "total": len(plan)}}


@router.get("/{sid}/report")
def report(sid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _own(sid, user, db)
    if s.status != "done":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "面试还没结束")
    return json.loads(s.report or "{}")

@router.get("/{sid}/export")
def export_session(sid: int, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    """导出整场面试数据（供后续蒸馏/分析使用）。"""
    s = _own(sid, user, db)
    tur = db.scalars(select(InterviewTurn).where(InterviewTurn.session_id == s.id)
                     .order_by(InterviewTurn.id)).all()
    return {"session": {"id": s.id, "title": s.title, "job_id": s.job_id,
                        "status": s.status, "score": s.score,
                        "created_at": str(s.created_at)},
            "planned": json.loads(s.planned or "[]"),
            "turns": [{"order": t.order, "category": t.category,
                       "question": t.question, "answer": t.answer,
                       "score": t.score, "feedback": t.feedback,
                       "is_followup": bool(t.is_followup)} for t in tur],
            "report": json.loads(s.report or "{}") if s.report else None}
