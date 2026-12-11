"""个人配置、能力对比、能力档案导出。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models.models import (
    Badge, Certificate, Competency, Course, Enrollment, Evidence, Job,
    JobRequirement, Milestone, User,
)
from ..seeddata import DISCIPLINES as DISCIPLINE_META
from ..services.competency import (
    DISCIPLINES, cohort_compare, competency_index, discipline_profile,
    evidence_detail, milestone_status, radar, score_map,
)
from .deps import current_user, get_db

router = APIRouter(prefix="/api", tags=["画像与对比"])

LEVELS = [
    {"code": "beginner", "name": "零基础", "desc": "从入门课开始，按依赖顺序学"},
    {"code": "foundation", "name": "有基础", "desc": "跳过导论，直接从进阶课开始"},
    {"code": "experienced", "name": "有项目经验", "desc": "以实战课和项目为主"},
]


class ProfileIn(BaseModel):
    level: str = Field(default="", pattern="^(|beginner|foundation|experienced)$")
    primary_discipline: str = Field(default="", max_length=20)
    secondary: list[str] = Field(default_factory=list)


@router.get("/profile/options")
def profile_options():
    return {"levels": LEVELS, "disciplines": DISCIPLINE_META}


@router.patch("/profile")
def update_profile(body: ProfileIn, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    if body.level:
        user.level = body.level
    if body.primary_discipline:
        user.primary_discipline = body.primary_discipline
    valid = {d["code"] for d in DISCIPLINE_META}
    sec = [d for d in body.secondary if d in valid and d != user.primary_discipline]
    user.secondary = ",".join(dict.fromkeys(sec))
    db.commit()
    return {"ok": True, "level": user.level, "primary": user.primary_discipline,
            "secondary": (user.secondary or "").split(",") if user.secondary else []}


@router.get("/compare")
def compare(job_id: int = Query(default=0), user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    data = cohort_compare(db, user)
    job = None
    if job_id:
        j = db.get(Job, job_id)
        if j:
            scores = score_map(db, user.id)
            comps = competency_index(db)
            reqs = db.scalars(select(JobRequirement)
                              .where(JobRequirement.job_id == job_id)).all()
            job = {"id": j.id, "title": j.title,
                   "requirements": [{"code": comps[r.competency_id].code,
                                     "title": comps[r.competency_id].title,
                                     "required": r.required_score,
                                     "mine": scores.get(r.competency_id, 0)}
                                    for r in reqs if r.competency_id in comps]}
    data["job"] = job
    data["discipline_profile"] = discipline_profile(db, user)
    return data


@router.get("/profile/export")
def export_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    scores = score_map(db, user.id)
    comps = list(db.scalars(select(Competency).order_by(Competency.sort)).all())
    items = [{"code": c.code, "title": c.title, "discipline": c.discipline,
              "score": scores.get(c.id, 0)} for c in comps]
    badges = db.scalars(select(Badge).where(Badge.user_id == user.id)).all()
    ms = {m.id: m for m in db.scalars(select(Milestone)).all()}
    finished_ids = [e.course_id for e in db.scalars(
        select(Enrollment).where(Enrollment.user_id == user.id,
                                 Enrollment.status == "finished")).all()]
    finished = db.scalars(select(Course).where(Course.id.in_(finished_ids))).all() if finished_ids else []
    return {
        "user": {"name": user.real_name, "school": user.school, "major": user.major,
                 "level": user.level, "primary": user.primary_discipline,
                 "secondary": user.secondary},
        "disciplines": discipline_profile(db, user),
        "competencies": items,
        "evidences": evidence_detail(db, user.id)[:30],
        "badges": [{"title": ms[b.milestone_id].title if b.milestone_id in ms else "",
                    "issued_at": str(b.issued_at)[:10]} for b in badges],
        "milestones": [m for m in milestone_status(db, user) if m["achieved"]],
        "courses": [{"title": c.title, "domain": c.domain, "hours": c.hours} for c in finished],
        "certificates": [{"title": c.title, "status": c.status, "kind": c.kind}
                         for c in db.scalars(select(Certificate)
                                             .where(Certificate.user_id == user.id)).all()],
    }


@router.post("/profile/onboard-done")
def onboard_done(user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.onboard_done = 1
    db.commit()
    return {"ok": True}
