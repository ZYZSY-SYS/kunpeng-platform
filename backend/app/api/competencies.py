"""能力项：列表、详情、覆盖课程与证据。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import (
    Competency, CompetencyDep, Course, CourseCompetency, Enrollment, Evidence,
    Resource, User,
)
from ..seeddata import DOMAINS
from ..services.competency import (
    competency_index, course_contributions, evidence_detail, level_of, score_map,
)
from .deps import current_user, get_db, optional_user

router = APIRouter(prefix="/api/competencies", tags=["能力"])


def _deps(db: Session) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {}
    for d in db.scalars(select(CompetencyDep)).all():
        out.setdefault(d.competency_id, []).append(d.requires_id)
    return out


@router.get("")
def list_competencies(discipline: str = "", user: User | None = Depends(optional_user),
                      db: Session = Depends(get_db)):
    scores = score_map(db, user.id) if user else {}
    stmt = select(Competency).order_by(Competency.sort)
    if discipline:
        stmt = stmt.where(Competency.discipline == discipline)
    comps = list(db.scalars(stmt).all())
    deps = _deps(db)
    by_id = {c.id: c for c in comps}
    course_count: dict[int, int] = {}
    for cc in db.scalars(select(CourseCompetency)).all():
        course_count[cc.competency_id] = course_count.get(cc.competency_id, 0) + 1
    gained: dict[int, int] = {}
    if user:
        for e in db.scalars(select(Evidence).where(Evidence.user_id == user.id)).all():
            gained[e.competency_id] = gained.get(e.competency_id, 0) + 1

    items = []
    for c in comps:
        s = scores.get(c.id, 0)
        items.append({
            "id": c.id, "code": c.code, "domain": c.domain, "discipline": c.discipline,
            "title": c.title, "level": c.level, "description": c.description,
            "score": s, "level_of": level_of(s),
            "prereqs": [by_id[p].code for p in deps.get(c.id, []) if p in by_id],
            "covered_by": course_count.get(c.id, 0),
            "evidence_count": gained.get(c.id, 0),
        })
    domains = []
    for d in DOMAINS:
        domain_items = [i for i in items if i["domain"] == d["code"]]
        if domain_items:
            domains.append({**d, "count": len(domain_items),
                            "avg": round(sum(i["score"] for i in domain_items) / len(domain_items))})
    discs = []
    for code in ["软件", "AI", "硬件", "系统云"]:
        group = [i for i in items if i["discipline"] == code]
        if group:
            discs.append({"code": code, "count": len(group),
                          "avg": round(sum(i["score"] for i in group) / len(group))})
    return {"domains": domains, "disciplines": discs, "items": items,
            "stats": {"total": len(items), "strong": sum(1 for i in items if i["score"] >= 70),
                      "avg": round(sum(i["score"] for i in items) / len(items)) if items else 0}}


@router.get("/{code}")
def competency_detail(code: str, user: User | None = Depends(optional_user),
                      db: Session = Depends(get_db)):
    comps = {c.code: c for c in db.scalars(select(Competency)).all()}
    c = comps.get(code)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "能力项不存在")
    by_id = competency_index(db)
    deps = _deps(db)
    dependents = [by_id[k].code for k, v in deps.items() if c.id in v]

    scores = score_map(db, user.id) if user else {}
    finished = {e.course_id for e in db.scalars(select(Enrollment).where(
        Enrollment.user_id == user.id, Enrollment.status == "finished")).all()} if user else set()
    covered = []
    for cc in db.scalars(select(CourseCompetency).where(
            CourseCompetency.competency_id == c.id)).all():
        course = db.get(Course, cc.course_id)
        if not course:
            continue
        covered.append({"course_id": course.id, "title": course.title, "emoji": course.emoji,
                        "hours": course.hours, "weight": cc.weight,
                        "finished": course.id in finished})
    covered.sort(key=lambda x: (not x["finished"], -x["weight"]))

    return {
        "item": {"id": c.id, "code": c.code, "domain": c.domain,
                 "discipline": c.discipline,
                 "title": c.title, "level": c.level, "description": c.description,
                 "score": scores.get(c.id, 0), "level_of": level_of(scores.get(c.id, 0))},
        "prereqs": [by_id[p].code for p in deps.get(c.id, []) if p in by_id],
        "dependents": dependents,
        "covered_by": covered,
        "evidences": evidence_detail(db, user.id, [c.id]) if user else [],
        "resources": [{"id": r.id, "title": r.title, "url": r.url, "kind": r.kind,
                       "provider": r.provider, "level": r.level, "note": r.note}
                      for r in db.scalars(select(Resource).where(
                          Resource.competency_id == c.id).order_by(Resource.sort)).all()],
    }
