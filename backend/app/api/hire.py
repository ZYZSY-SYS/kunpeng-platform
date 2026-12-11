"""招聘端：岗位技术路线、候选人筛选、企业认证与学习任务。"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models.models import (
    Application, Certificate, Course, CourseCompetency, Job, JobRequirement,
    PlanTask, User,
)
from ..services.competency import competency_index, job_match, score_map
from .deps import get_db, require_roles

router = APIRouter(prefix="/api/hire", tags=["招聘端"])
hr_or_admin = require_roles("hr", "admin")


class CertIn(BaseModel):
    job_id: int
    user_id: int
    title: str = Field(default="", max_length=120)


class TaskIn(BaseModel):
    job_id: int
    user_id: int
    due_days: int = Field(default=14, ge=1, le=90)


def _job_route(db: Session, job: Job, comps) -> dict:
    reqs = db.scalars(select(JobRequirement).where(JobRequirement.job_id == job.id)).all()
    course_ids = set()
    for r in reqs:
        for cc in db.scalars(select(CourseCompetency)
                             .where(CourseCompetency.competency_id == r.competency_id)).all():
            course_ids.add(cc.course_id)
    courses = list(db.scalars(select(Course).where(Course.id.in_(course_ids or [-1]))).all())
    return {"job_id": job.id, "title": job.title, "company": job.company,
            "city": job.city, "salary_min": job.salary_min, "salary_max": job.salary_max,
            "requirements": [{"code": comps[r.competency_id].code if r.competency_id in comps else "",
                              "title": comps[r.competency_id].title if r.competency_id in comps else "",
                              "required": r.required_score} for r in reqs],
            "courses": [{"id": c.id, "title": c.title, "hours": c.hours} for c in courses],
            "hours": sum(c.hours for c in courses)}


@router.get("/overview")
def overview(user: User = Depends(hr_or_admin), db: Session = Depends(get_db)):
    comps = competency_index(db)
    jobs = list(db.scalars(select(Job).where(Job.status == "open").order_by(Job.id)).all())
    out = []
    for j in jobs:
        route = _job_route(db, j, comps)
        applicants = db.scalar(select(func.count(Application.id))
                               .where(Application.job_id == j.id)) or 0
        route["applicants"] = applicants
        out.append(route)
    certs = db.scalar(select(func.count(Certificate.id))
                      .where(Certificate.issuer == "enterprise")) or 0
    return {"jobs": out, "stats": {"jobs": len(jobs), "enterprise_certs": certs}}


@router.get("/candidates")
def candidates(job_id: int, user: User = Depends(hr_or_admin),
               db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位不存在")
    students = list(db.scalars(select(User).where(User.role_code == "student")).all())
    comps = competency_index(db)
    out = []
    for s in students:
        m = job_match(db, s, job)
        certs = db.scalars(select(Certificate).where(
            Certificate.user_id == s.id, Certificate.status == "approved")).all()
        app = db.scalar(select(Application).where(Application.user_id == s.id,
                                                  Application.job_id == job.id))
        top = sorted([r for r in m["requirements"] if r["status"] == "已具备"],
                     key=lambda r: -r["have"])[:2]
        out.append({"user_id": s.id, "name": s.real_name, "school": s.school,
                    "match": m["match"], "satisfied": m["satisfied"],
                    "required": m["required"],
                    "strengths": [{"code": r["code"], "title": r["title"]} for r in top],
                    "certificates": [{"title": c.title, "issuer": c.issuer}
                                     for c in certs],
                    "applied": bool(app),
                    "application_status": app.status if app else ""})
    out.sort(key=lambda x: (-x["match"], -x["satisfied"]))
    return {"job": {"id": job.id, "title": job.title, "company": job.company},
            "items": out}


@router.post("/certificates", status_code=201)
def issue_certificate(body: CertIn, user: User = Depends(hr_or_admin),
                      db: Session = Depends(get_db)):
    job = db.get(Job, body.job_id)
    student = db.get(User, body.user_id)
    if not job or not student:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位或学员不存在")
    reqs = db.scalars(select(JobRequirement)
                      .where(JobRequirement.job_id == job.id)).all()
    if not reqs:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "该岗位没有技术路线")
    m = job_match(db, student, job)
    if m["match"] < 50:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"候选人匹配度 {m['match']}% 偏低，建议先完成学习任务")
    title = body.title or f"{job.title} 岗位能力认证"
    c = Certificate(user_id=student.id, competency_id=reqs[0].competency_id,
                    title=title, kind="route", weight=0, status="approved",
                    issuer="enterprise", issuer_name=job.company,
                    note=f"{job.company} 依据岗位技术路线签发")
    db.add(c)
    db.commit()
    return {"id": c.id, "title": title, "issuer": "enterprise",
            "issuer_name": job.company}


@router.get("/certificates")
def list_certificates(job_id: int = 0, user: User = Depends(hr_or_admin),
                      db: Session = Depends(get_db)):
    stmt = select(Certificate).where(Certificate.issuer == "enterprise")
    rows = db.scalars(stmt.order_by(Certificate.id.desc())).all()
    users = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    return {"items": [{"id": c.id, "title": c.title, "user": users.get(c.user_id, ""),
                       "issuer_name": c.issuer_name,
                       "date": str(c.created_at)[:10]} for c in rows]}


@router.post("/tasks", status_code=201)
def assign_task(body: TaskIn, user: User = Depends(hr_or_admin),
                db: Session = Depends(get_db)):
    job = db.get(Job, body.job_id)
    student = db.get(User, body.user_id)
    if not job or not student:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位或学员不存在")
    due = (dt.date.today() + dt.timedelta(days=body.due_days)).isoformat()
    t = PlanTask(user_id=student.id, week_no=1,
                 title=f"企业任务：{job.company}《{job.title}》岗位路线",
                 due_date=due)
    db.add(t)
    db.commit()
    return {"id": t.id, "due_date": due}
