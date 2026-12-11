"""随堂测验：取题、判分、错题解释、测验证据。"""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import Evidence, Lesson, QuizAttempt, QuizQuestion, User
from ..services import gamify
from ..services.competency import competency_index, issue_badges
from .deps import current_user, get_db

router = APIRouter(prefix="/api/lessons", tags=["随堂测验"])


class QuizIn(BaseModel):
    answers: dict[str, list[int]] = Field(default_factory=dict)


@router.get("/{lesson_id}/quiz")
def get_quiz(lesson_id: int, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    ls = db.get(Lesson, lesson_id)
    if not ls:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课时不存在")
    if ls.quiz_json:
        try:
            custom = json.loads(ls.quiz_json)
            questions = custom.get("questions", [])
        except Exception:
            questions = []
        if questions:
            return {"questions": [{"id": i + 1, "stem": x.get("stem", ""),
                                   "options": x.get("options", [])}
                                  for i, x in enumerate(questions)],
                    "last": None, "custom": True}
    rows = db.scalars(select(QuizQuestion).where(QuizQuestion.lesson_id == lesson_id)
                      .order_by(QuizQuestion.sort, QuizQuestion.id)).all()
    last = db.scalar(select(QuizAttempt).where(
        QuizAttempt.user_id == user.id, QuizAttempt.lesson_id == lesson_id)
        .order_by(QuizAttempt.id.desc()))
    return {
        "questions": [{"id": q.id, "stem": q.stem,
                       "options": json.loads(q.options)} for q in rows],
        "last": ({"score": last.score, "total": last.total,
                  "created_at": str(last.created_at)[:10]} if last else None),
    }


@router.post("/{lesson_id}/quiz")
def submit_quiz(lesson_id: int, body: QuizIn, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    ls = db.get(Lesson, lesson_id)
    if not ls:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课时不存在")
    if ls.quiz_json:
        try:
            custom = json.loads(ls.quiz_json)
        except Exception:
            custom = {}
        qs = custom.get("questions", [])
        if qs:
            score, details = 0, []
            for i, x in enumerate(qs):
                right = int(x.get("answer", 0))
                picked = sorted(set(body.answers.get(str(i + 1), [])))
                ok = picked == [right]
                if ok:
                    score += 1
                details.append({"id": i + 1, "correct": ok, "picked": picked,
                                "answer": [right],
                                "explanation": x.get("explain", "") or "",
                                "competency": ""})
            total = max(1, len(qs))
            pct = round(score / total * 100)
            db.add(QuizAttempt(user_id=user.id, lesson_id=lesson_id, score=score,
                               total=total, answers=json.dumps(body.answers, ensure_ascii=False)))
            before = user.points or 0
            if pct >= 60:
                gamify.award(db, user, 10, "通过随堂测验", "quiz")
            db.commit()
            badges = issue_badges(db, user)
            db.commit()
            return {"score": score, "total": total, "pct": pct, "details": details,
                    "evidence_created": [], "badges_earned": badges,
                    "points": user.points,
                    "points_gained": (user.points or 0) - before,
                    "streak": user.streak or 0}
    rows = db.scalars(select(QuizQuestion).where(QuizQuestion.lesson_id == lesson_id)
                      .order_by(QuizQuestion.sort, QuizQuestion.id)).all()
    if not rows:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "本节没有测验题")

    comps = competency_index(db)
    score, details, hit_comps = 0, [], set()
    for q in rows:
        picked = sorted(set(body.answers.get(str(q.id), [])))
        correct = sorted({int(x) for x in str(q.answer).split(",") if x.strip().isdigit()})
        ok = picked == correct
        if ok:
            score += 1
            if q.competency_id:
                hit_comps.add(q.competency_id)
        details.append({
            "id": q.id, "correct": ok,
            "picked": picked, "answer": correct,
            "explanation": q.explanation,
            "competency": comps[q.competency_id].code if q.competency_id in comps else "",
        })

    total = len(rows)
    pct = round(score / total * 100)
    db.add(QuizAttempt(user_id=user.id, lesson_id=lesson_id, score=score, total=total,
                       answers=json.dumps(body.answers, ensure_ascii=False)))

    created = []
    if pct >= 60:
        for cid in hit_comps:
            exist = db.scalar(select(Evidence).where(
                Evidence.user_id == user.id, Evidence.competency_id == cid,
                Evidence.source_type == "quiz", Evidence.source_id == lesson_id))
            if exist:
                continue
            ev = Evidence(user_id=user.id, competency_id=cid, source_type="quiz",
                          source_id=lesson_id, weight=5,
                          note=f"随堂测验通过（{score}/{total}）", verified=1)
            db.add(ev)
            created.append({"code": comps[cid].code, "weight": 5})
    before = user.points or 0
    if pct >= 60 and created:
        gamify.award(db, user, 10, "通过随堂测验", "quiz")
    db.commit()
    badges = issue_badges(db, user)
    db.commit()
    return {"score": score, "total": total, "pct": pct, "details": details,
            "evidence_created": created, "badges_earned": badges,
            "points": user.points, "points_gained": (user.points or 0) - before,
            "streak": user.streak or 0}
