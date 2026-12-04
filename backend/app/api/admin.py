"""教学端：概览、课程-能力映射维护、学员能力看板、教师认定证据。"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..models.models import (
    Application, Badge, Certificate, Competency, Course, CourseCompetency,
    Enrollment, Evidence, Job, Lesson, Resource, User,
)
from ..services import gamify
from ..services.competency import competency_index, issue_badges, score_map
from .deps import get_db, require_roles

router = APIRouter(prefix="/api/admin", tags=["教学端"])
teacher_or_admin = require_roles("teacher", "admin")


@router.get("/overview")
def overview(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    students = db.scalar(select(func.count(User.id)).where(User.role_code == "student")) or 0
    courses = db.scalar(select(func.count(Course.id))) or 0
    evidences = db.scalar(select(func.count(Evidence.id))) or 0
    badges = db.scalar(select(func.count(Badge.id))) or 0
    jobs = db.scalar(select(func.count(Job.id)).where(Job.status == "open")) or 0
    apps = db.scalar(select(func.count(Application.id))) or 0

    domain_rows = db.execute(
        select(Competency.domain, func.avg(Evidence.weight))
        .join(Evidence, Evidence.competency_id == Competency.id)
        .group_by(Competency.domain)).all()
    top = db.execute(
        select(Competency.code, Competency.title, func.sum(Evidence.weight))
        .join(Evidence, Evidence.competency_id == Competency.id)
        .group_by(Competency.id).order_by(func.sum(Evidence.weight).desc()).limit(5)).all()
    return {
        "kpi": {"students": students, "courses": courses, "evidences": evidences,
                "badges": badges, "jobs": jobs, "applications": apps},
        "domain_avg": [{"domain": d, "avg": round(float(a or 0), 1)} for d, a in domain_rows],
        "top_competencies": [{"code": c, "title": t, "score": int(s or 0)} for c, t, s in top],
    }


@router.get("/courses")
def admin_courses(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    comps = competency_index(db)
    out = []
    for c in db.scalars(select(Course).order_by(Course.id)).all():
        contrib = list(db.scalars(select(CourseCompetency)
                                  .where(CourseCompetency.course_id == c.id)).all())
        lessons = db.scalar(select(func.count(Lesson.id))
                            .where(Lesson.course_id == c.id)) or 0
        out.append({"id": c.id, "code": c.code, "title": c.title, "domain": c.domain,
                    "kind": c.kind, "hours": c.hours, "status": c.status,
                    "lessons": lessons,
                    "contributions": [{"competency_id": x.competency_id,
                                       "code": comps[x.competency_id].code if x.competency_id in comps else "",
                                       "title": comps[x.competency_id].title if x.competency_id in comps else "",
                                       "weight": x.weight} for x in contrib]})
    all_comp = [{"id": c.id, "code": c.code, "title": c.title, "domain": c.domain}
                for c in db.scalars(select(Competency).order_by(Competency.sort)).all()]
    return {"items": out, "competencies": all_comp}


class MappingIn(BaseModel):
    items: list[dict]


@router.put("/courses/{cid}/competencies")
def set_mapping(cid: int, body: MappingIn, user: User = Depends(teacher_or_admin),
                db: Session = Depends(get_db)):
    if not db.get(Course, cid):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    valid = {c.id for c in db.scalars(select(Competency)).all()}
    db.execute(delete(CourseCompetency).where(CourseCompetency.course_id == cid))
    for item in body.items:
        comp_id = int(item.get("competency_id", 0))
        weight = int(item.get("weight", 0))
        if comp_id not in valid or not 0 < weight <= 100:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "能力项或权重不合法")
        db.add(CourseCompetency(course_id=cid, competency_id=comp_id, weight=weight))
    db.commit()
    return {"ok": True, "count": len(body.items)}


class EvidenceIn(BaseModel):
    username: str
    competency_code: str
    weight: int = Field(ge=1, le=100)
    note: str = Field(default="", max_length=200)


@router.post("/evidence", status_code=201)
def add_evidence(body: EvidenceIn, user: User = Depends(teacher_or_admin),
                 db: Session = Depends(get_db)):
    student = db.scalar(select(User).where(User.username == body.username))
    if not student or student.role_code != "student":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "学员不存在")
    comp = db.scalar(select(Competency).where(Competency.code == body.competency_code))
    if not comp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "能力项不存在")
    ev = Evidence(user_id=student.id, competency_id=comp.id, source_type="manual",
                  source_id=int(dt.datetime.now().timestamp()) % 100000,
                  weight=body.weight, note=body.note or f"{user.real_name} 认定", verified=1)
    db.add(ev)
    db.commit()
    db.refresh(ev)
    badges = issue_badges(db, student)
    db.commit()
    return {"ok": True, "evidence_id": ev.id, "badges": badges}


@router.get("/students")
def students(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).where(User.role_code == "student").order_by(User.id)).all()
    out = []
    for s in rows:
        scores = score_map(db, s.id)
        badges = db.scalar(select(func.count(Badge.id)).where(Badge.user_id == s.id)) or 0
        finished = db.scalar(select(func.count(Enrollment.id)).where(
            Enrollment.user_id == s.id, Enrollment.status == "finished")) or 0
        out.append({"id": s.id, "name": s.real_name, "username": s.username,
                    "school": s.school, "major": s.major,
                    "avg_score": round(sum(scores.values()) / 26) if scores else 0,
                    "strong": sum(1 for v in scores.values() if v >= 70),
                    "badges": badges, "finished": finished, "points": s.points})
    return {"items": out}


class ResourceIn(BaseModel):
    competency_code: str
    title: str = Field(min_length=2, max_length=120)
    url: str = Field(min_length=8, max_length=300)
    kind: str = "doc"
    provider: str = "官方"
    level: str = "入门"
    note: str = Field(default="", max_length=200)


@router.get("/resources")
def admin_resources(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    comps = competency_index(db)
    rows = db.scalars(select(Resource).order_by(Resource.competency_id, Resource.sort)).all()
    return {"items": [{"id": r.id, "title": r.title, "url": r.url, "kind": r.kind,
                       "provider": r.provider, "level": r.level,
                       "competency": comps[r.competency_id].code if r.competency_id in comps else ""}
                      for r in rows]}


@router.post("/resources", status_code=201)
def add_resource(body: ResourceIn, user: User = Depends(teacher_or_admin),
                 db: Session = Depends(get_db)):
    comp = db.scalar(select(Competency).where(Competency.code == body.competency_code))
    if not comp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "能力项不存在")
    if body.kind not in ("syntax", "doc", "repo", "course", "blog"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "资源类型不合法")
    r = Resource(competency_id=comp.id, title=body.title, url=body.url, kind=body.kind,
                 provider=body.provider, level=body.level, note=body.note, sort=99)
    db.add(r)
    db.commit()
    db.refresh(r)
    return {"id": r.id}


@router.delete("/resources/{rid}")
def delete_resource(rid: int, user: User = Depends(teacher_or_admin),
                    db: Session = Depends(get_db)):
    r = db.get(Resource, rid)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "资源不存在")
    db.delete(r)
    db.commit()
    return {"ok": True}


class CertReviewIn(BaseModel):
    action: str  # approve / reject
    weight: int | None = None
    note: str = ""


@router.get("/certificates")
def admin_certificates(status_filter: str = "",
                       user: User = Depends(teacher_or_admin),
                       db: Session = Depends(get_db)):
    comps = competency_index(db)
    stmt = select(Certificate).order_by(Certificate.id.desc())
    if status_filter:
        stmt = stmt.where(Certificate.status == status_filter)
    rows = db.scalars(stmt).all()
    users = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    return {"items": [{
        "id": c.id, "title": c.title, "url": c.url, "kind": c.kind,
        "weight": c.weight, "status": c.status, "note": c.note,
        "reviewer_note": c.reviewer_note, "user": users.get(c.user_id, ""),
        "competency": ({"code": comps[c.competency_id].code,
                        "title": comps[c.competency_id].title}
                       if c.competency_id in comps else None),
        "created_at": str(c.created_at)[:10],
    } for c in rows]}


@router.patch("/certificates/{cert_id}")
def review_certificate(cert_id: int, body: CertReviewIn,
                       user: User = Depends(teacher_or_admin),
                       db: Session = Depends(get_db)):
    if body.action not in ("approve", "reject"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "action 只能是 approve / reject")
    c = db.get(Certificate, cert_id)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "证书不存在")
    if c.status != "pending":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "该记录已处理")
    c.status = "approved" if body.action == "approve" else "rejected"
    c.reviewer_note = body.note or None
    c.reviewed_at = dt.datetime.now()
    badges = []
    if body.action == "approve":
        weight = body.weight if body.weight else c.weight
        c.weight = weight
        exist = db.scalar(select(Evidence).where(
            Evidence.user_id == c.user_id, Evidence.competency_id == c.competency_id,
            Evidence.source_type == "certificate", Evidence.source_id == c.id))
        if not exist:
            db.add(Evidence(user_id=c.user_id, competency_id=c.competency_id,
                            source_type="certificate", source_id=c.id,
                            weight=weight, note=f"证书/作品认定：{c.title}",
                            url=c.url, verified=1))
        db.flush()
        student = db.get(User, c.user_id)
        gamify.award(db, student, 20, "证书/作品认定通过", "certificate")
        badges = issue_badges(db, student)
    db.commit()
    return {"ok": True, "status": c.status, "badges": badges}


@router.get("/applications")
def applications(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    rows = db.execute(select(Application, Job, User)
                      .join(Job, Job.id == Application.job_id)
                      .join(User, User.id == Application.user_id)
                      .order_by(Application.id.desc())).all()
    return {"items": [{"id": a.id, "candidate": u.real_name, "school": u.school,
                       "job": j.title, "status": a.status,
                       "match_snapshot": a.match_snapshot,
                       "created_at": str(a.created_at)[:10]} for a, j, u in rows]}


class StatusIn(BaseModel):
    status: str


@router.patch("/applications/{app_id}")
def update_application(app_id: int, body: StatusIn,
                       user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    allowed = ["已投递", "已查看", "面试中", "已录用", "未通过"]
    if body.status not in allowed:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"状态只能是 {allowed}")
    row = db.get(Application, app_id)
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "投递不存在")
    row.status = body.status
    row.updated_at = dt.datetime.now()
    db.commit()
    return {"ok": True, "status": row.status}
