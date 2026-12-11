"""岗位：列表（带匹配度）、详情、投递。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models.models import (
    Application, Course, CourseCompetency, Enrollment, Job, JobRequirement,
    Resource, User,
)
from ..services.competency import competency_index, job_match
from .deps import current_user, get_db, optional_user

router = APIRouter(prefix="/api/jobs", tags=["岗位"])

APP_STATUS = ["已投递", "已查看", "面试中", "已录用", "未通过"]


def _hr_for(db: Session) -> dict | None:
    hr = db.scalar(select(User).where(User.role_code == "hr").order_by(User.id))
    return {"id": hr.id, "name": hr.real_name} if hr else None


def _card(db: Session, j: Job, user: User | None) -> dict:
    m = job_match(db, user, j)
    hr = _hr_for(db)
    return {"id": j.id, "title": j.title, "company": j.company, "city": j.city,
            "hr_id": hr["id"] if hr else 0,
            "salary_min": j.salary_min, "salary_max": j.salary_max,
            "education": j.education, "experience": j.experience,
            "tags": [t for t in (j.tags or "").split(",") if t],
            "description": j.description, "hr_name": j.hr_name,
            "match": m["match"], "satisfied": m["satisfied"],
            "required": m["required"], "missing": m["missing"]}


@router.get("")
def list_jobs(q: str = Query(default="", max_length=60), city: str = "",
              db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    stmt = select(Job).where(Job.status == "open")
    if q.strip():
        kw = f"%{q.strip()}%"
        stmt = stmt.where(or_(Job.title.like(kw), Job.company.like(kw), Job.tags.like(kw),
                              Job.city.like(kw)))
    if city:
        stmt = stmt.where(Job.city == city)
    rows = db.scalars(stmt.order_by(Job.id)).all()
    applied = {r[0] for r in db.execute(select(Application.job_id).where(
        Application.user_id == user.id)).all()} if user else set()
    cities = [r[0] for r in db.execute(select(Job.city).where(Job.status == "open")
                                       .distinct().order_by(Job.city)).all()]
    items = [{**_card(db, j, user), "applied": j.id in applied} for j in rows]
    items.sort(key=lambda x: -x["match"])
    return {"items": items, "cities": cities,
            "stats": {"total": len(items),
                      "match70": sum(1 for i in items if i["match"] >= 70)}}


@router.get("/my/applications")
def my_applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(Application, Job).join(Job, Job.id == Application.job_id)
                      .where(Application.user_id == user.id)
                      .order_by(Application.id.desc())).all()
    return {"items": [{**_card(db, j, user),
                       "application": {"id": a.id, "status": a.status, "note": a.note,
                                       "match_snapshot": a.match_snapshot,
                                       "created_at": str(a.created_at)[:10]}}
                      for a, j in rows]}


@router.get("/{job_id}")
def job_detail(job_id: int, db: Session = Depends(get_db),
               user: User | None = Depends(optional_user)):
    j = db.get(Job, job_id)
    if not j:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位不存在")
    m = job_match(db, user, j)
    app_row = db.scalar(select(Application).where(Application.user_id == user.id,
                                                  Application.job_id == job_id)) if user else None
    reqs = db.scalars(select(JobRequirement).where(JobRequirement.job_id == job_id)).all()
    hr = _hr_for(db)

    comps = competency_index(db)
    code_map = {c.code: c for c in comps.values()}
    finished = {e.course_id for e in db.scalars(select(Enrollment).where(
        Enrollment.user_id == user.id, Enrollment.status == "finished")).all()} if user else set()

    # 每条能力要求挂上"能学它的课程"与"学习资源"，让岗位详情可以直接开始补差距
    requirements = []
    for r in m["requirements"]:
        comp = code_map.get(r["code"])
        courses, resources = [], []
        if comp:
            rows = db.execute(
                select(CourseCompetency, Course)
                .join(Course, Course.id == CourseCompetency.course_id)
                .where(CourseCompetency.competency_id == comp.id)
                .order_by(CourseCompetency.weight.desc())).all()
            courses = [{"id": c.id, "title": c.title, "emoji": c.emoji,
                        "hours": c.hours, "weight": cc.weight,
                        "finished": c.id in finished} for cc, c in rows[:3]]
            resources = [{"title": x.title, "url": x.url, "provider": x.provider,
                          "kind": x.kind} for x in db.scalars(
                select(Resource).where(Resource.competency_id == comp.id)
                .order_by(Resource.sort).limit(3)).all()]
        requirements.append({**r, "courses": courses, "resources": resources})

    return {
        **_card(db, j, user),
        "requirements": requirements, "gap_courses": m["gap_courses"],
        "match_detail": {"match": m["match"], "satisfied": m["satisfied"],
                         "partial": m["partial"], "missing": m["missing"],
                         "required": m["required"]},
        "application": ({"id": app_row.id, "status": app_row.status,
                         "match_snapshot": app_row.match_snapshot} if app_row else None),
        "status_flow": APP_STATUS,
        "requirements_count": len(reqs),
    }


class ApplyIn(BaseModel):
    note: str = Field(default="", max_length=500)


@router.post("/{job_id}/apply", status_code=201)
def apply(job_id: int, body: ApplyIn, user: User = Depends(current_user),
          db: Session = Depends(get_db)):
    j = db.get(Job, job_id)
    if not j or j.status != "open":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位不存在或已关闭")
    if db.scalar(select(Application).where(Application.user_id == user.id,
                                           Application.job_id == job_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "已投递过该岗位")
    m = job_match(db, user, j)
    app_row = Application(user_id=user.id, job_id=job_id, status="已投递",
                          note=body.note.strip() or None,
                          match_snapshot=f"{m['satisfied']}/{m['required']}")
    db.add(app_row)
    db.commit()
    db.refresh(app_row)
    return {"ok": True, "id": app_row.id, "match_snapshot": app_row.match_snapshot}


@router.delete("/applications/{app_id}")
def withdraw(app_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Application, app_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "投递不存在")
    if row.status != "已投递":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "该状态不可撤回")
    db.delete(row)
    db.commit()
    return {"ok": True}
