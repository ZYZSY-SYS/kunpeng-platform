"""教学端：概览、课程-能力映射维护、学员能力看板、教师认定证据。"""
from __future__ import annotations

import datetime as dt
import pathlib
import html
import json
import re
import uuid
import zipfile

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..models.models import (
    Application, AssignmentTemplate, Badge, Certificate, Chapter, Competency, Course,
    CheckinSession, ClassGroup, ClassMember, CourseAnnouncement, CourseCheckin, CourseCompetency, CourseDiscipline, CourseVideo, Enrollment, Evidence, Job, JobRequirement,
    InterviewSession, InterviewTurn, LearningTask, Lesson, Resource, TaskSubmission, User,
)
from ..services import gamify
from ..services import interview as iv_svc
from ..services.competency import (competency_index, issue_badges, job_match,
                                   score_map)
from .deps import get_db, require_roles

router = APIRouter(prefix="/api/admin", tags=["教学端"])
teacher_or_admin = require_roles("teacher", "admin")


@router.get("/overview")
def overview(user: User = Depends(require_roles("teacher", "admin", "hr")),
             db: Session = Depends(get_db)):
    is_admin = user.role_code == "admin"
    q = select(ClassGroup)
    if not is_admin:
        q = q.where(ClassGroup.teacher_id == user.id)
    classes = db.scalars(q.order_by(ClassGroup.id.desc())).all()
    class_ids = [c.id for c in classes]

    member_ids = [m.user_id for m in db.scalars(
        select(ClassMember).where(ClassMember.class_id.in_(class_ids or [-1]))).all()]
    students = len(set(member_ids))

    cq = select(Course)
    if not is_admin:
        cq = cq.where(Course.teacher_id == user.id)
    courses = db.scalars(cq).all()
    pending = len([c for c in courses if c.status == "pending"])
    course_ids = [c.id for c in classes if c.course_id]

    today = dt.date.today().isoformat()
    checkins = db.scalar(select(func.count(CourseCheckin.id)).where(
        CourseCheckin.course_id.in_(course_ids or [-1]),
        CourseCheckin.day == today)) or 0

    names = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    class_rows = []
    for c in classes:
        members = db.scalars(select(ClassMember).where(ClassMember.class_id == c.id)).all()
        avg = 0
        if c.course_id and members:
            vals = []
            for m in members:
                e = db.scalar(select(Enrollment).where(Enrollment.user_id == m.user_id,
                                                       Enrollment.course_id == c.course_id))
                vals.append(e.progress if e else 0)
            avg = round(sum(vals) / len(vals))
        ck = db.scalar(select(func.count(CourseCheckin.id)).where(
            CourseCheckin.course_id == c.course_id,
            CourseCheckin.day == today)) or 0 if c.course_id else 0
        class_rows.append({"id": c.id, "name": c.name,
                           "kind_label": "社会学生" if c.kind == "social" else "在校学生",
                           "course": db.get(Course, c.course_id).title if c.course_id else "",
                           "members": len(members), "progress": avg, "checkins": ck})

    tasks = db.scalars(select(LearningTask).where(
        LearningTask.class_id.in_(class_ids or [-1]))).all()
    tmap = {t.id: t for t in tasks}
    subs = db.scalars(select(TaskSubmission).where(
        TaskSubmission.task_id.in_(list(tmap.keys()) or [-1]))
        .order_by(TaskSubmission.id.desc()).limit(8)).all()
    cmap = {c.id: c.name for c in classes}
    submission_rows = [{"student": names.get(s.student_id, ""),
                        "task": tmap[s.task_id].title if s.task_id in tmap else "",
                        "class": cmap.get(tmap[s.task_id].class_id, "") if s.task_id in tmap else "",
                        "time": str(s.created_at)[:16]} for s in subs]

    return {"kpi": {"classes": len(classes), "students": students,
                    "courses": len(courses), "pending": pending,
                    "checkins_today": checkins},
            "classes": class_rows, "submissions": submission_rows}


@router.get("/courses")
def admin_courses(user: User = Depends(require_roles("teacher", "admin", "hr")),
                  db: Session = Depends(get_db)):
    comps = competency_index(db)
    teachers = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    out = []
    for c in db.scalars(select(Course).order_by(Course.id)).all():
        contrib = list(db.scalars(select(CourseCompetency)
                                  .where(CourseCompetency.course_id == c.id)).all())
        lessons = db.scalar(select(func.count(Lesson.id))
                            .where(Lesson.course_id == c.id)) or 0
        out.append({"id": c.id, "code": c.code, "title": c.title, "domain": c.domain,
                    "kind": c.kind, "hours": c.hours, "status": c.status,
                    "teacher": teachers.get(c.teacher_id, ""),
                    "lessons": lessons,
                    "contributions": [{"competency_id": x.competency_id,
                                       "code": comps[x.competency_id].code if x.competency_id in comps else "",
                                       "title": comps[x.competency_id].title if x.competency_id in comps else "",
                                       "weight": x.weight} for x in contrib]})
    all_comp = [{"id": c.id, "code": c.code, "title": c.title, "domain": c.domain}
                for c in db.scalars(select(Competency).order_by(Competency.sort)).all()]
    return {"items": out, "competencies": all_comp}


class LessonIn(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    kind: str = "video"
    quiz_json: str = ""
    sandbox_task_id: str | None = None
    duration_min: int = Field(default=20, ge=1, le=300)
    video_url: str = ""
    attachment_url: str = ""
    attachment_name: str = ""
    content: str = ""


class ChapterIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    subtitle: str = ""
    lessons: list[LessonIn] = []


class CourseCreateIn(BaseModel):
    title: str = Field(min_length=2, max_length=80)
    subtitle: str = ""
    domain: str = "系统"
    kind: str = "理论+实验"
    course_level: str = "入门"
    hours: int = Field(default=20, ge=1, le=200)
    summary: str = ""
    outcomes: str = ""
    tags: str = ""
    emoji: str = "📘"
    disciplines: list[str] = []
    competencies: list[dict] = []
    chapters: list[ChapterIn] = []


@router.post("/courses", status_code=201)
def create_course(body: CourseCreateIn,
                  user: User = Depends(require_roles("teacher", "admin", "hr")),
                  db: Session = Depends(get_db)):
    import uuid
    lessons = [ls for ch in body.chapters for ls in ch.lessons]
    if not lessons:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "至少需要一个课时")

    for ls in lessons:
        if not (ls.video_url or ls.attachment_url or ls.content):
            raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                f"课时「{ls.title}」需要视频、文档或文字内容中的至少一种")
    code = "K-" + uuid.uuid4().hex[:6].upper()
    c = Course(code=code, title=body.title, subtitle=body.subtitle or body.title,
               domain=body.domain, kind=body.kind, course_level=body.course_level,
               hours=body.hours, summary=body.summary, outcomes=body.outcomes,
               tags=body.tags, emoji=body.emoji,
               status="published" if user.role_code == "admin" else "pending",
               teacher_id=user.id)
    db.add(c)
    db.flush()
    for disc in body.disciplines:
        if disc:
            db.add(CourseDiscipline(course_id=c.id, discipline=disc))
    comps_by_code = {c.code: c for c in db.scalars(select(Competency)).all()}
    for item in body.competencies:
        comp = comps_by_code.get(str(item.get("code", "")))
        if comp:
            db.add(CourseCompetency(course_id=c.id, competency_id=comp.id,
                                    weight=max(5, min(60, int(item.get("weight", 20))))))
    for ci, ch in enumerate(body.chapters, start=1):
        chapter = Chapter(course_id=c.id, title=ch.title, sort=ci)
        db.add(chapter)
        db.flush()
        for li, ls in enumerate(ch.lessons, start=1):
            db.add(Lesson(course_id=c.id, chapter_id=chapter.id, title=ls.title,
                          kind=ls.kind, duration_min=ls.duration_min,
                          content=ls.content or None,
                          video_url=ls.video_url or None,
                          attachment_url=ls.attachment_url or None,
                          attachment_name=ls.attachment_name or None,
                          quiz_json=ls.quiz_json or None,
                          sandbox_task_id=ls.sandbox_task_id or None, sort=li))
    db.commit()
    return {"id": c.id, "code": c.code, "title": c.title}


class CourseStatusIn(BaseModel):
    status: str = Field(pattern="^(published|offline|rejected|pending)$")
    note: str = ""


@router.patch("/courses/{cid}/status")
def set_course_status(cid: int, body: CourseStatusIn,
                      user: User = Depends(require_roles("admin")),
                      db: Session = Depends(get_db)):
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    c.status = body.status
    db.commit()
    return {"ok": True, "status": c.status}


class JobCreateIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    company: str = Field(min_length=2, max_length=100)
    city: str = "深圳"
    course_ids: list[int] = []
    salary_min: int = 0
    salary_max: int = 0
    education: str = "本科"
    experience: str = "应届"
    description: str = ""
    tags: str = ""
    requirements: list[dict] = []


@router.get("/jobs")
def admin_jobs(user: User = Depends(require_roles("teacher", "admin", "hr")),
               db: Session = Depends(get_db)):
    comps = competency_index(db)
    courses = list(db.scalars(select(Course).where(Course.status == "published")).all())
    by_comp: dict[int, list] = {}
    for cc in db.scalars(select(CourseCompetency)).all():
        by_comp.setdefault(cc.competency_id, []).append(
            {"id": cc.course.id if hasattr(cc, "course") else cc.course_id,
             "title": next((x.title for x in courses if x.id == cc.course_id), ""),
             "hours": next((x.hours for x in courses if x.id == cc.course_id), 0)})
    out = []
    for j in db.scalars(select(Job).order_by(Job.id.desc())).all():
        reqs = db.scalars(select(JobRequirement).where(JobRequirement.job_id == j.id)).all()
        need_courses = {}
        for r in reqs:
            for c in by_comp.get(r.competency_id, []):
                need_courses[c["id"]] = c
        selected = []
        try:
            ids = json.loads(j.course_ids or "[]")
        except Exception:
            ids = []
        if ids:
            selected = [{"id": c.id, "title": c.title, "hours": c.hours}
                        for c in db.scalars(select(Course).where(Course.id.in_(ids))).all()]
            for c in selected:
                need_courses[c["id"]] = c
        out.append({
            "id": j.id, "title": j.title, "company": j.company, "city": j.city,
            "selected_courses": selected,
            "salary_min": j.salary_min, "salary_max": j.salary_max,
            "status": j.status, "tags": j.tags,
            "requirements": [{"code": comps[r.competency_id].code if r.competency_id in comps else "",
                              "title": comps[r.competency_id].title if r.competency_id in comps else "",
                              "required": r.required_score} for r in reqs],
            "learning": {"courses": list(need_courses.values())[:6],
                         "hours": sum(c["hours"] for c in need_courses.values())},
        })
    return {"items": out,
            "competencies": [{"code": c.code, "title": c.title}
                             for c in db.scalars(select(Competency).order_by(Competency.sort)).all()]}


@router.post("/jobs", status_code=201)
def create_job(body: JobCreateIn, user: User = Depends(require_roles("teacher", "admin", "hr")),
               db: Session = Depends(get_db)):
    j = Job(title=body.title, company=body.company, city=body.city,
            salary_min=body.salary_min, salary_max=body.salary_max,
            education=body.education, experience=body.experience,
            description=body.description or None, tags=body.tags or None,
            status="open", created_by=user.id,
            course_ids=json.dumps(body.course_ids or [], ensure_ascii=False))
    db.add(j)
    db.flush()
    comps_by_code = {c.code: c for c in db.scalars(select(Competency)).all()}
    for item in body.requirements:
        comp = comps_by_code.get(str(item.get("code", "")))
        if comp:
            db.add(JobRequirement(job_id=j.id, competency_id=comp.id,
                                  required_score=max(10, min(100, int(item.get("required", 60))))))
    db.commit()
    return {"id": j.id, "title": j.title}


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
def students(user: User = Depends(require_roles("teacher", "admin", "hr")),
             db: Session = Depends(get_db)):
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


@router.get("/hr-overview")
def hr_overview(user: User = Depends(require_roles("teacher", "admin", "hr")),
                db: Session = Depends(get_db)):
    jobs = db.scalars(select(Job).order_by(Job.id.desc())).all()
    if user.role_code == "hr":
        mine = [j for j in jobs if j.created_by == user.id]
        jobs = mine or jobs
    job_ids = [j.id for j in jobs]
    rows = db.execute(select(Application, Job, User)
                      .join(Job, Job.id == Application.job_id)
                      .join(User, User.id == Application.user_id)
                      .where(Application.job_id.in_(job_ids))
                      .order_by(Application.id.desc())).all() if job_ids else []
    counts: dict[int, int] = {}
    for a, j, u in rows:
        counts[j.id] = counts.get(j.id, 0) + 1
    recent = []
    for a, j, u in rows[:8]:
        m = job_match(db, u, j)
        recent.append({"candidate": u.real_name, "school": u.school,
                       "job": j.title, "match": m["match"], "status": a.status,
                       "created_at": str(a.created_at)[:10]})
    jobs_summary = [{"id": j.id, "title": j.title, "company": j.company,
                     "city": j.city, "status": j.status,
                     "applications": counts.get(j.id, 0)} for j in jobs[:8]]
    return {"stats": {"jobs": len(jobs),
                      "open": sum(1 for j in jobs if j.status == "open"),
                      "applications": len(rows),
                      "interviewing": sum(1 for x in rows if x[0].status in ("面试中", "已查看")),
                      "hired": sum(1 for x in rows if x[0].status == "已录用")},
            "recent": recent, "jobs": jobs_summary}


TRACK_DEFS = [
    ("programming", "编程能力", ("编程", "算法", "SQL", "数据", "迁移", "代码", "软件", "编译")),
    ("computer_org", "计算机组成原理", ("组成", "CPU", "指令", "计组", "处理器", "ARM", "架构")),
    ("network", "网络工程技术", ("网络", "TCP", "协议", "路由", "交换", "运维")),
    ("hardware", "硬件与画图", ("硬件", "电路", "BMC", "固件", "部件", "故障", "边缘设备")),
]


@router.get("/ai-screening")
def ai_screening(user: User = Depends(require_roles("teacher", "admin", "hr")),
                 db: Session = Depends(get_db)):
    """企业 AI 初筛：按学员能力证据给出四个方向分数与建议。"""
    rows = db.execute(select(Application, Job, User)
                      .join(Job, Job.id == Application.job_id)
                      .join(User, User.id == Application.user_id)
                      .order_by(Application.id.desc())).all()
    comps = list(competency_index(db).values())
    resources = {d["key"]: d["resources"] for d in iv_svc.DIRECTIONS}
    labels = {d["key"]: d["label"] for d in iv_svc.DIRECTIONS}
    items = []
    for a, j, u in rows:
        scores = score_map(db, u.id)
        tracks = []
        for key, label, keys in TRACK_DEFS:
            ids = [c.id for c in comps if any(k in (c.title or "") or k in (c.code or "") for k in keys)]
            vals = [scores.get(cid, 0) for cid in ids] if ids else []
            score = round(sum(vals) / len(vals)) if vals else 0
            tracks.append({"key": key, "label": labels.get(key, label),
                           "score": score, "comps": len(ids)})
        m = job_match(db, u, j)
        overall = round(sum(t["score"] for t in tracks) / 4)
        ivs = db.scalars(select(InterviewSession)
                         .where(InterviewSession.user_id == u.id,
                                InterviewSession.status == "done")
                         .order_by(InterviewSession.score.desc())).all()
        iv_best = ivs[0].score if ivs else 0
        sess = ivs[0] if ivs else db.scalars(
            select(InterviewSession).where(InterviewSession.user_id == u.id)
            .order_by(InterviewSession.id.desc())).first()
        turns = []
        if sess:
            for t in db.scalars(select(InterviewTurn)
                                .where(InterviewTurn.session_id == sess.id)
                                .order_by(InterviewTurn.id)).all():
                turns.append({"cat": t.category, "q": t.question,
                              "a": t.answer or "", "score": t.score,
                              "feedback": t.feedback or "",
                              "followup": bool(t.is_followup)})
        interview = ({"id": sess.id, "title": sess.title, "score": sess.score,
                      "status": sess.status, "date": str(sess.created_at)[:16],
                      "turns": turns} if sess else None)
        if overall >= 70 and m["match"] >= 60:
            decision, note = "建议通过", "能力项与岗位要求匹配度较高"
        elif overall >= 45 or m["match"] >= 50:
            decision, note = "待定", "部分能力达到要求，建议追加面试确认"
        else:
            decision, note = "不通过", "能力证据不足或与岗位要求差距较大"
        items.append({"id": a.id, "candidate": u.real_name, "school": u.school,
                      "job": j.title, "status": a.status, "match": m["match"],
                      "tracks": tracks, "overall": overall,
                      "interview_score": iv_best, "interview_count": len(ivs),
                      "interview": interview,
                      "decision": decision, "note": note,
                      "resources": [{"key": t["key"], "label": t["label"],
                                     "items": resources.get(t["key"], [])}
                                    for t in tracks]})
    return {"items": items, "directions": iv_svc.DIRECTIONS}


@router.get("/applications")
def applications(user: User = Depends(require_roles("teacher", "admin", "hr")),
                 db: Session = Depends(get_db)):
    rows = db.execute(select(Application, Job, User)
                      .join(Job, Job.id == Application.job_id)
                      .join(User, User.id == Application.user_id)
                      .order_by(Application.id.desc())).all()
    items = []
    for a, j, u in rows:
        m = job_match(db, u, j)
        gaps = [r for r in m["requirements"] if r["status"] != "已具备"]
        items.append({
            "id": a.id, "candidate": u.real_name, "school": u.school,
            "user_id": u.id,
            "major": u.major, "job": j.title, "job_id": j.id, "status": a.status,
            "match_snapshot": a.match_snapshot,
            "match": m["match"], "satisfied": m["satisfied"],
            "required": m["required"], "missing": m["missing"],
            "requirements": m["requirements"], "gaps": gaps,
            "courses": m["gap_courses"],
            "created_at": str(a.created_at)[:10]})
    return {"items": items}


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

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = ""
    course_id: int | None = None
    due_date: str | None = None
    points: int = 0


class VideoIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = ""
    url: str = Field(min_length=1, max_length=400)


def _task_row(db: Session, t: LearningTask) -> dict:
    course = db.get(Course, t.course_id) if t.course_id else None
    return {"id": t.id, "title": t.title, "description": t.description or "",
            "course_id": t.course_id, "course": course.title if course else "",
            "due_date": t.due_date or "", "points": t.points,
            "created_at": str(t.created_at)[:16]}


@router.get("/tasks")
def admin_tasks(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    q = select(LearningTask).order_by(LearningTask.id.desc())
    if user.role_code != "admin":
        q = q.where(LearningTask.teacher_id == user.id)
    names = {c.id: c.name for c in db.scalars(select(ClassGroup)).all()}
    items = []
    for t in db.scalars(q).all():
        row = _task_row(db, t)
        row["class"] = names.get(t.class_id, "全部学员")
        row["submissions"] = db.scalar(select(func.count(TaskSubmission.id)).where(
            TaskSubmission.task_id == t.id)) or 0
        items.append(row)
    courses = [{"id": c.id, "title": c.title} for c in db.scalars(select(Course)).all()]
    return {"items": items, "courses": courses}


@router.post("/tasks")
def create_task(body: TaskIn, user: User = Depends(teacher_or_admin),
                db: Session = Depends(get_db)):
    t = LearningTask(teacher_id=user.id, title=body.title.strip(),
                     description=body.description.strip(), course_id=body.course_id,
                     due_date=body.due_date or None, points=body.points)
    db.add(t)
    db.commit()
    db.refresh(t)
    return _task_row(db, t)


@router.get("/videos")
def admin_videos(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    q = select(CourseVideo).order_by(CourseVideo.id.desc())
    if user.role_code != "admin":
        q = q.where(CourseVideo.teacher_id == user.id)
    names = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    return {"items": [{"id": v.id, "title": v.title, "description": v.description or "",
                       "url": v.url, "teacher": names.get(v.teacher_id, ""),
                       "created_at": str(v.created_at)[:16]}
                      for v in db.scalars(q).all()]}


@router.post("/videos")
def create_video(body: VideoIn, user: User = Depends(teacher_or_admin),
                 db: Session = Depends(get_db)):
    v = CourseVideo(teacher_id=user.id, title=body.title.strip(),
                    description=body.description.strip(), url=body.url)
    db.add(v)
    db.commit()
    db.refresh(v)
    return {"id": v.id, "title": v.title, "url": v.url}

class ClassIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: str = "campus"
    course_id: int | None = None


def _class_row(db: Session, c: ClassGroup) -> dict:
    course = db.get(Course, c.course_id) if c.course_id else None
    n = db.scalar(select(func.count(ClassMember.id)).where(ClassMember.class_id == c.id)) or 0
    return {"id": c.id, "name": c.name, "kind": c.kind,
            "kind_label": "社会学生" if c.kind == "social" else "在校学生",
            "course_id": c.course_id, "course": course.title if course else "",
            "members": n, "created_at": str(c.created_at)[:10]}


@router.get("/classes")
def list_classes(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    q = select(ClassGroup).order_by(ClassGroup.id.desc())
    if user.role_code != "admin":
        q = q.where(ClassGroup.teacher_id == user.id)
    return {"items": [_class_row(db, c) for c in db.scalars(q).all()],
            "courses": [{"id": c.id, "title": c.title}
                        for c in db.scalars(select(Course)).all()]}


@router.post("/classes")
def create_class(body: ClassIn, user: User = Depends(teacher_or_admin),
                 db: Session = Depends(get_db)):
    c = ClassGroup(teacher_id=user.id, name=body.name.strip(),
                   kind=body.kind if body.kind in ("social", "campus") else "campus",
                   course_id=body.course_id)
    db.add(c)
    db.commit()
    db.refresh(c)
    return _class_row(db, c)


class ClassBindIn(BaseModel):
    course_id: int | None = None


@router.patch("/classes/{cid}")
def update_class(cid: int, body: ClassBindIn, user: User = Depends(teacher_or_admin),
                 db: Session = Depends(get_db)):
    c = db.get(ClassGroup, cid)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    if body.course_id:
        course = db.get(Course, body.course_id)
        if not course:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    c.course_id = body.course_id
    db.commit()
    return {"ok": True, "course_id": c.course_id}


@router.get("/classes/{cid}")
def class_detail(cid: int, user: User = Depends(teacher_or_admin),
                 db: Session = Depends(get_db)):
    c = db.get(ClassGroup, cid)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    members = db.scalars(select(ClassMember).where(ClassMember.class_id == c.id)).all()
    rows = []
    for m in members:
        u = db.get(User, m.user_id)
        if not u:
            continue
        progress = 0
        if c.course_id:
            e = db.scalar(select(Enrollment).where(Enrollment.user_id == u.id,
                                                   Enrollment.course_id == c.course_id))
            progress = e.progress if e else 0
        rows.append({"id": u.id, "name": u.real_name, "school": u.school or "",
                     "major": u.major or "", "progress": progress})
    rows.sort(key=lambda x: x["progress"], reverse=True)
    tasks = db.scalars(select(LearningTask).where(LearningTask.class_id == c.id)
                       .order_by(LearningTask.id.desc())).all()
    today = dt.date.today().isoformat()
    checked = []
    if c.course_id:
        ids = [m.user_id for m in members]
        rows_ck = db.scalars(select(CourseCheckin).where(
            CourseCheckin.course_id == c.course_id, CourseCheckin.day == today,
            CourseCheckin.user_id.in_(ids or [-1]))).all()
        names = {u.id: u.real_name for u in db.scalars(select(User)).all()}
        checked = [{"user_id": r.user_id, "name": names.get(r.user_id, ""),
                    "time": str(r.created_at)[11:16]} for r in rows_ck]
    task_rows = []
    for t in tasks:
        n = db.scalar(select(func.count(TaskSubmission.id)).where(
            TaskSubmission.task_id == t.id)) or 0
        task_rows.append({"id": t.id, "title": t.title, "due_date": t.due_date or "",
                          "points": t.points, "submissions": n,
                          "kind": t.kind or "file", "sandbox_task_id": t.sandbox_task_id,
                          "description": t.description or ""})
    return {"class": _class_row(db, c), "members": rows,
            "tasks": task_rows,
            "checkin": {"day": today, "checked": checked,
                        "count": len(checked), "total": len(members)}}


@router.post("/classes/{cid}/tasks")
def class_task(cid: int, body: TaskIn, user: User = Depends(teacher_or_admin),
               db: Session = Depends(get_db)):
    c = db.get(ClassGroup, cid)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    t = LearningTask(teacher_id=user.id, title=body.title.strip(),
                     description=body.description.strip(), class_id=cid,
                     course_id=body.course_id or c.course_id,
                     due_date=body.due_date or None, points=body.points)
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": t.id, "title": t.title}


@router.post("/classes/{cid}/checkin-open")
def open_checkin(cid: int, user: User = Depends(teacher_or_admin),
                 db: Session = Depends(get_db)):
    c = db.get(ClassGroup, cid)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    if not c.course_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "请先给班级绑定课程")
    row = CourseAnnouncement(course_id=c.course_id, teacher_id=user.id,
                             title="课堂签到已开始",
                             content="老师在课堂页发起了签到，请在「进入课堂 → 在线签到」完成签到。",
                             scope="统一发布")
    db.add(row)
    db.commit()
    return {"ok": True}


@router.get("/classes/{cid}/submissions")
def class_submissions(cid: int, user: User = Depends(teacher_or_admin),
                      db: Session = Depends(get_db)):
    c = db.get(ClassGroup, cid)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    tasks = db.scalars(select(LearningTask).where(LearningTask.class_id == cid)).all()
    tmap = {t.id: t.title for t in tasks}
    names = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    rows = db.scalars(select(TaskSubmission)
                      .where(TaskSubmission.task_id.in_(list(tmap.keys()) or [-1]))
                      .order_by(TaskSubmission.id.desc())).all()
    return {"items": [{"task_id": r.task_id, "task": tmap.get(r.task_id, ""),
                       "student": names.get(r.student_id, ""),
                       "content": r.content or "",
                       "attachment_url": r.attachment_url or "",
                       "attachment_name": r.attachment_name or "",
                       "created_at": str(r.created_at)[:16]} for r in rows]}


@router.get("/courses/{cid}")
def course_detail(cid: int, user: User = Depends(require_roles("teacher", "admin", "hr")),
                  db: Session = Depends(get_db)):
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    chapters = db.scalars(select(Chapter).where(Chapter.course_id == c.id)
                          .order_by(Chapter.sort)).all()
    out = []
    for ch in chapters:
        lessons = db.scalars(select(Lesson).where(Lesson.chapter_id == ch.id)
                             .order_by(Lesson.sort)).all()
        out.append({"title": ch.title, "lessons": [
            {"title": l.title, "kind": l.kind, "duration_min": l.duration_min,
             "video_url": l.video_url or "", "attachment_url": l.attachment_url or "",
             "attachment_name": l.attachment_name or "", "content": l.content or "",
             "quiz_json": l.quiz_json or "", "sandbox_task_id": l.sandbox_task_id or ""}
            for l in lessons]})
    return {"id": c.id, "title": c.title, "subtitle": c.subtitle or "",
            "domain": c.domain, "kind": c.kind, "level": c.course_level,
            "hours": c.hours, "summary": c.summary or "", "chapters": out}

SPLIT_TEMPLATES = {
    "迁移": [
        ("迁移评估与依赖分析", ["存量资产盘点", "依赖扫描与风险分级", "迁移方案选型"]),
        ("环境与工具链准备", ["目标环境规划", "编译与运行环境搭建", "验证用例准备"]),
        ("应用适配与改造", ["兼容性问题定位", "代码与配置适配", "中间件替换"]),
        ("性能验证与压测", ["基准测试设计", "瓶颈定位", "性能调优"]),
        ("上线切换与回滚", ["灰度发布方案", "数据校验", "回滚预案"]),
    ],
    "系统": [
        ("安装与初始化", ["安装介质准备", "系统安装", "基础配置"]),
        ("用户与权限", ["用户与用户组", "文件权限", "sudo 与安全策略"]),
        ("网络配置", ["网络接口与路由", "防火墙策略", "远程访问"]),
        ("服务管理", ["systemd 单元", "常用服务部署", "日志排查"]),
        ("安全加固", ["基线检查", "漏洞修复", "审计与监控"]),
    ],
    "数据库": [
        ("体系结构与部署", ["数据库架构", "安装部署", "连接与参数"]),
        ("SQL 与数据建模", ["SQL 基础", "索引设计", "事务与锁"]),
        ("备份与恢复", ["物理备份", "逻辑备份", "恢复演练"]),
        ("性能调优", ["执行计划", "慢查询分析", "参数调优"]),
        ("高可用与迁移", ["主备搭建", "切换演练", "数据迁移"]),
    ],
    "AI": [
        ("数据与数学基础", ["数据清洗", "特征工程", "评估指标"]),
        ("模型基础", ["神经网络基础", "预训练模型", "微调方法"]),
        ("RAG 与知识库", ["文档切分", "向量检索", "答案生成与评测"]),
        ("训练与调优", ["训练流程", "超参调整", "效果评估"]),
        ("部署与运维", ["推理服务", "性能优化", "监控与迭代"]),
    ],
    "硬件": [
        ("架构基础", ["ARM 体系结构", "指令集与流水线", "内存模型"]),
        ("编译与工具链", ["交叉编译", "编译优化选项", "依赖库适配"]),
        ("性能分析", ["性能计数器", "热点定位", "Profiling 工具"]),
        ("调优实践", ["指令级优化", "缓存友好设计", "并行化"]),
        ("验收与交付", ["基准测试", "报告输出", "交付清单"]),
    ],
}
DEFAULT_TEMPLATE = [
    ("课程导论", ["课程目标与学习路径", "环境准备", "预备知识"]),
    ("核心概念", ["基本概念", "关键原理", "常见误区"]),
    ("动手实践", ["实验一：基础操作", "实验二：综合案例", "实验三：排错"]),
    ("项目实战", ["需求分析", "方案设计", "实现与验收"]),
    ("总结与进阶", ["知识串讲", "能力自测", "进阶方向"]),
]


class SplitIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    summary: str = ""
    hours: int = 20
    level: str = "入门"
    domain: str = ""


@router.post("/courses/ai-split")
def ai_split_course(body: SplitIn,
                    user: User = Depends(require_roles("teacher", "admin", "hr"))):
    """规则生成课程拆解：按学科关键词套用章节模板，学时均分到课时。"""
    text = f"{body.title} {body.summary} {body.domain}"
    template = DEFAULT_TEMPLATE
    for key, tpl in SPLIT_TEMPLATES.items():
        if key in text:
            template = tpl
            break
    total_lessons = sum(len(x[1]) for x in template)
    per = max(10, round(body.hours * 60 / total_lessons / 5) * 5)
    chapters = []
    for ch_title, lessons in template:
        chapters.append({"title": ch_title, "lessons": [
            {"title": ls, "kind": "video" if i == 0 else ("doc" if i == len(lessons) - 1 else "lab"),
             "duration_min": per, "content": "", "video_url": "", "attachment_url": "",
             "attachment_name": ""}
            for i, ls in enumerate(lessons)]})
    return {"chapters": chapters,
            "note": f"按「{body.level}」难度与 {body.hours} 学时生成，每课时约 {per} 分钟；可应用后手动调整。"}

class AssignmentIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = ""
    due_date: str | None = None
    points: int = 0
    kind: str = "file"
    sandbox_task_id: str | None = None


class PublishIn(BaseModel):
    class_id: int


@router.get("/assignments")
def list_assignments(user: User = Depends(teacher_or_admin), db: Session = Depends(get_db)):
    q = select(AssignmentTemplate).order_by(AssignmentTemplate.id.desc())
    if user.role_code != "admin":
        q = q.where(AssignmentTemplate.teacher_id == user.id)
    classes = db.scalars(select(ClassGroup)).all()
    if user.role_code != "admin":
        classes = [c for c in classes if c.teacher_id == user.id]
    items = []
    for x in db.scalars(q).all():
        tids = [t.id for t in db.scalars(select(LearningTask).where(
            LearningTask.title == x.title, LearningTask.teacher_id == x.teacher_id)).all()]
        n = db.scalar(select(func.count(TaskSubmission.id)).where(
            TaskSubmission.task_id.in_(tids or [-1]))) or 0
        items.append({"id": x.id, "title": x.title, "description": x.description or "",
                      "due_date": x.due_date or "", "points": x.points,
                      "kind": x.kind or "file", "sandbox_task_id": x.sandbox_task_id,
                      "created_at": str(x.created_at)[:10], "submissions": n})
    return {"items": items,
            "classes": [{"id": c.id, "name": c.name} for c in classes]}


@router.post("/assignments")
def save_assignment(body: AssignmentIn, user: User = Depends(teacher_or_admin),
                    db: Session = Depends(get_db)):
    a = AssignmentTemplate(teacher_id=user.id, title=body.title.strip(),
                           description=body.description.strip(),
                           due_date=body.due_date or None, points=body.points,
                           kind=body.kind if body.kind in ("file", "code", "hardware") else "file",
                           sandbox_task_id=body.sandbox_task_id or None)
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"id": a.id, "title": a.title}


@router.post("/assignments/{aid}/publish")
def publish_assignment(aid: int, body: PublishIn, user: User = Depends(teacher_or_admin),
                       db: Session = Depends(get_db)):
    a = db.get(AssignmentTemplate, aid)
    if not a or (user.role_code != "admin" and a.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "作业不存在")
    c = db.get(ClassGroup, body.class_id)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    t = LearningTask(teacher_id=user.id, title=a.title, description=a.description,
                     class_id=c.id, course_id=c.course_id,
                     due_date=a.due_date, points=a.points,
                     kind=a.kind or "file", sandbox_task_id=a.sandbox_task_id)
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": t.id, "title": t.title, "class_id": c.id}

class AnnouncementIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1, max_length=4000)
    scope: str = "统一发布"


@router.post("/courses/{cid}/announcements")
def create_announcement(cid: int, body: AnnouncementIn,
                        user: User = Depends(teacher_or_admin),
                        db: Session = Depends(get_db)):
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    row = CourseAnnouncement(course_id=cid, teacher_id=user.id,
                             title=body.title.strip(), content=body.content.strip(),
                             scope=body.scope if body.scope in ("统一发布", "分班发布") else "统一发布")
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "title": row.title}


@router.get("/assignments/{aid}/submissions")
def assignment_submissions(aid: int, user: User = Depends(teacher_or_admin),
                           db: Session = Depends(get_db)):
    a = db.get(AssignmentTemplate, aid)
    if not a or (user.role_code != "admin" and a.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "作业不存在")
    # 同名任务（发布到班级后生成）的提交都算进来
    tasks = db.scalars(select(LearningTask).where(LearningTask.title == a.title,
                                                  LearningTask.teacher_id == a.teacher_id)).all()
    ids = [t.id for t in tasks]
    names = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    rows = db.scalars(select(TaskSubmission).where(TaskSubmission.task_id.in_(ids or [-1]))
                      .order_by(TaskSubmission.id.desc())).all()
    tmap = {t.id: t.title for t in tasks}
    return {"items": [{"id": r.id, "student": names.get(r.student_id, ""), "task": tmap.get(r.task_id, ""),
                       "content": r.content or "",
                       "attachment_url": r.attachment_url or "",
                       "attachment_name": r.attachment_name or "",
                       "code": r.code or "", "language": r.language or "",
                       "score": r.score, "comment": r.comment or "",
                       "created_at": str(r.created_at)[:16]} for r in rows]}

@router.get("/tasks/{tid}/submissions")
def task_submissions(tid: int, user: User = Depends(teacher_or_admin),
                     db: Session = Depends(get_db)):
    t = db.get(LearningTask, tid)
    if not t or (user.role_code != "admin" and t.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    names = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    rows = db.scalars(select(TaskSubmission).where(TaskSubmission.task_id == tid)
                      .order_by(TaskSubmission.id.desc())).all()
    return {"task": t.title, "items": [{"id": r.id, "student": names.get(r.student_id, ""),
                                        "content": r.content or "",
                                        "attachment_url": r.attachment_url or "",
                                        "attachment_name": r.attachment_name or "",
                                        "code": r.code or "", "language": r.language or "",
                                        "score": r.score, "comment": r.comment or "",
                                        "created_at": str(r.created_at)[:16]} for r in rows]}

@router.put("/courses/{cid}")
def update_course(cid: int, body: CourseCreateIn,
                  user: User = Depends(require_roles("teacher", "admin", "hr")),
                  db: Session = Depends(get_db)):
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    if user.role_code != "admin" and c.teacher_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "只能修改自己的课程")
    lessons_in = [ls for ch in body.chapters for ls in ch.lessons]
    if not lessons_in:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "至少需要一个课时")
    for ls in lessons_in:
        if not (ls.video_url or ls.attachment_url or ls.content):
            raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                f"课时「{ls.title}」需要视频、文档或文字内容中的至少一种")

    c.title = body.title
    c.subtitle = body.subtitle or body.title
    c.domain = body.domain
    c.kind = body.kind
    c.course_level = body.course_level
    c.hours = body.hours
    c.summary = body.summary
    c.outcomes = body.outcomes
    c.tags = body.tags
    if user.role_code != "admin":
        c.status = "pending"

    db.query(Lesson).filter(Lesson.course_id == cid).delete(synchronize_session=False)
    db.query(Chapter).filter(Chapter.course_id == cid).delete(synchronize_session=False)
    db.flush()
    comps_by_code = {x.code: x for x in db.scalars(select(Competency)).all()}
    db.query(CourseCompetency).filter(CourseCompetency.course_id == cid).delete(synchronize_session=False)
    for item in body.competencies:
        comp = comps_by_code.get(str(item.get("code", "")))
        if comp:
            db.add(CourseCompetency(course_id=cid, competency_id=comp.id,
                                    weight=max(5, min(60, int(item.get("weight", 20))))))
    for ci, ch in enumerate(body.chapters, start=1):
        chapter = Chapter(course_id=cid, title=ch.title, sort=ci)
        db.add(chapter)
        db.flush()
        for li, ls in enumerate(ch.lessons, start=1):
            db.add(Lesson(course_id=cid, chapter_id=chapter.id, title=ls.title,
                          kind=ls.kind, duration_min=ls.duration_min,
                          video_url=ls.video_url or None,
                          attachment_url=ls.attachment_url or None,
                          attachment_name=ls.attachment_name or None,
                          quiz_json=ls.quiz_json or None,
                          sandbox_task_id=ls.sandbox_task_id or None, sort=li))
    db.commit()
    return {"ok": True, "id": cid, "status": c.status}


@router.get("/courses/{cid}/admin-view")
def admin_course_view(cid: int, user: User = Depends(teacher_or_admin),
                      db: Session = Depends(get_db)):
    return course_detail(cid, user, db)

class CheckinSessionIn(BaseModel):
    mode: str = "click"
    duration_min: int = 30
    location: str = ""


def _session_row(s: CheckinSession) -> dict:
    now = dt.datetime.utcnow()
    return {"id": s.id, "mode": s.mode, "duration_min": s.duration_min,
            "location": s.location or "", "code": s.code,
            "open_at": str(s.open_at)[11:16], "close_at": str(s.close_at)[11:16],
            "active": s.close_at > now,
            "remaining": max(0, int((s.close_at - now).total_seconds() // 60))}


@router.post("/classes/{cid}/checkin-sessions")
def open_checkin_session(cid: int, body: CheckinSessionIn,
                         user: User = Depends(teacher_or_admin),
                         db: Session = Depends(get_db)):
    c = db.get(ClassGroup, cid)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    if not c.course_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "请先给班级绑定课程")
    mode = body.mode if body.mode in ("click", "qrcode", "location") else "click"
    duration = max(5, min(120, body.duration_min or 30))
    now = dt.datetime.utcnow()
    code = uuid.uuid4().hex[:4].upper()
    s = CheckinSession(class_id=cid, course_id=c.course_id, teacher_id=user.id,
                       mode=mode, duration_min=duration,
                       location=(body.location or "").strip() or None,
                       code=code, open_at=now,
                       close_at=now + dt.timedelta(minutes=duration))
    db.add(s)
    db.commit()
    db.refresh(s)
    return _session_row(s)


@router.get("/classes/{cid}/checkin")
def class_checkin(cid: int, user: User = Depends(teacher_or_admin),
                  db: Session = Depends(get_db)):
    c = db.get(ClassGroup, cid)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    members = db.scalars(select(ClassMember).where(ClassMember.class_id == cid)).all()
    names = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    today = dt.date.today().isoformat()
    signed = []
    if c.course_id:
        rows = db.scalars(select(CourseCheckin).where(
            CourseCheckin.course_id == c.course_id, CourseCheckin.day == today)).all()
        names_set = {m.user_id for m in members}
        signed = [{"user_id": r.user_id, "name": names.get(r.user_id, ""),
                   "time": str(r.created_at)[11:16]} for r in rows
                  if r.user_id in names_set]
    signed_ids = {x["user_id"] for x in signed}
    unsigned = [{"user_id": m.user_id, "name": names.get(m.user_id, "")}
                for m in members if m.user_id not in signed_ids]
    sessions = db.scalars(select(CheckinSession).where(CheckinSession.class_id == cid)
                          .order_by(CheckinSession.id.desc()).limit(5)).all()
    return {"class": _class_row(db, c), "day": today,
            "signed": sorted(signed, key=lambda x: x["time"]),
            "unsigned": unsigned,
            "sessions": [_session_row(s) for s in sessions]}

class GradeIn(BaseModel):
    score: int = 0
    comment: str = ""


@router.patch("/submissions/{sid}/grade")
def grade_submission(sid: int, body: GradeIn,
                     user: User = Depends(teacher_or_admin),
                     db: Session = Depends(get_db)):
    sub = db.get(TaskSubmission, sid)
    if not sub:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "提交不存在")
    task = db.get(LearningTask, sub.task_id)
    if not task or (user.role_code != "admin" and task.teacher_id != user.id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "无权批改该提交")
    sub.score = max(0, min(100, body.score))
    sub.comment = body.comment.strip()[:600]
    db.commit()
    return {"ok": True, "id": sub.id, "score": sub.score, "comment": sub.comment}

def _extract_doc_text(path: pathlib.Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        try:
            with zipfile.ZipFile(path) as z:
                xml = z.read("word/document.xml").decode("utf-8", "ignore")
            parts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", xml, re.S)
            text = "\n".join(html.unescape(x) for x in parts if x.strip())
            return text, ""
        except Exception:
            return "", "docx 解析失败"
    if suffix == ".pptx":
        try:
            with zipfile.ZipFile(path) as z:
                names = sorted([n for n in z.namelist()
                                if re.match(r"ppt/slides/slide\d+\.xml$", n)],
                               key=lambda n: int(re.search(r"(\d+)", n).group(1)))
                lines = []
                for n in names:
                    xml = z.read(n).decode("utf-8", "ignore")
                    parts = re.findall(r"<a:t>(.*?)</a:t>", xml, re.S)
                    txt = " ".join(html.unescape(x) for x in parts if x.strip())
                    if txt:
                        lines.append(txt)
            return "\n\n".join(lines), ""
        except Exception:
            return "", "pptx 解析失败"
    if suffix == ".pdf":
        return "", "PDF 暂不支持自动提取正文，可手动补充"
    return "", "该格式暂不支持自动提取"


class ParseDocIn(BaseModel):
    url: str


@router.post("/parse-doc")
def parse_doc(body: ParseDocIn, user: User = Depends(teacher_or_admin)):
    if not body.url.startswith("/uploads/"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "只支持已上传的课程文件")
    name = pathlib.Path(body.url).name
    base = pathlib.Path(__file__).resolve().parents[2] / "static" / "uploads"
    path = base / name
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "文件不存在")
    text, note = _extract_doc_text(path)
    return {"text": text[:40000], "chars": len(text), "note": note}

class JobCoursesIn(BaseModel):
    competencies: list[str] = []


@router.post("/jobs/ai-courses")
def job_ai_courses(body: JobCoursesIn,
                   user: User = Depends(require_roles("teacher", "admin", "hr")),
                   db: Session = Depends(get_db)):
    """按岗位能力要求推荐已上架课程（规则匹配）。"""
    comps = {c.code: c for c in db.scalars(select(Competency)).all()}
    codes = [c for c in body.competencies if c in comps]
    ids = [comps[c].id for c in codes]
    rows = db.scalars(select(CourseCompetency).where(CourseCompetency.competency_id.in_(ids))).all() if ids else []
    hit: dict[int, set] = {}
    for r in rows:
        hit.setdefault(r.course_id, set()).add(r.competency_id)
    courses = {c.id: c for c in db.scalars(select(Course).where(Course.status == "published")).all()}
    code_by_id = {comps[c].id: c for c in codes}
    items = []
    for cid, comp_ids in hit.items():
        c = courses.get(cid)
        if not c:
            continue
        matched = [code_by_id[x] for x in comp_ids if x in code_by_id]
        items.append({"id": c.id, "title": c.title, "hours": c.hours,
                      "emoji": c.emoji or "📘", "matched": matched,
                      "reason": "覆盖岗位能力：" + "、".join(matched)})
    items.sort(key=lambda x: (-len(x["matched"]), -x["hours"]))
    if not items:
        items = [{"id": c.id, "title": c.title, "hours": c.hours,
                  "emoji": c.emoji or "📘", "matched": [],
                  "reason": "平台热门课程，可用于岗位基础培养"}
                 for c in list(courses.values())[:6]]
    return {"items": items[:10], "total": len(items)}
