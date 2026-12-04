"""项目实战：项目库、报名、交付物提交、教师审核与项目证据。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models.models import (
    Evidence, Project, ProjectCompetency, ProjectEnrollment, ProjectSubmission,
    ProjectTask, User,
)
from ..services import gamify
from ..services.competency import competency_index, issue_badges
from .deps import current_user, get_db, optional_user

router = APIRouter(prefix="/api/projects", tags=["项目实战"])


class EnrollIn(BaseModel):
    pass


class SubmitIn(BaseModel):
    task_id: int
    content: str = Field(min_length=2, max_length=2000)
    url: str = Field(default="", max_length=300)


class ReviewIn(BaseModel):
    action: str  # approve / reject
    feedback: str = ""
    score: int = Field(default=10, ge=0, le=50)


def _project_view(db: Session, p: Project, user: User | None) -> dict:
    comps = competency_index(db)
    tasks = db.scalars(select(ProjectTask).where(ProjectTask.project_id == p.id)
                       .order_by(ProjectTask.order)).all()
    pc = db.scalars(select(ProjectCompetency)
                    .where(ProjectCompetency.project_id == p.id)).all()
    enr = None
    subs = []
    if user:
        enr = db.scalar(select(ProjectEnrollment).where(
            ProjectEnrollment.project_id == p.id, ProjectEnrollment.user_id == user.id))
        if enr:
            subs = db.scalars(select(ProjectSubmission).where(
                ProjectSubmission.enrollment_id == enr.id)
                .order_by(ProjectSubmission.id)).all()
    by_task = {}
    for s in subs:
        by_task.setdefault(s.task_id, []).append({
            "id": s.id, "status": s.status, "content": s.content, "url": s.url,
            "feedback": s.feedback, "score": s.score})
    return {
        "id": p.id, "code": p.code, "title": p.title, "subtitle": p.subtitle,
        "scenario": p.scenario, "difficulty": p.difficulty, "hours": p.hours,
        "team_size": p.team_size, "emoji": p.emoji,
        "tags": [x for x in (p.tags or "").split(",") if x],
        "tasks": [{"id": t.id, "order": t.order, "title": t.title, "desc": t.desc,
                   "deliverable": t.deliverable, "submissions": by_task.get(t.id, [])}
                  for t in tasks],
        "competencies": [{"code": comps[c.competency_id].code,
                          "title": comps[c.competency_id].title,
                          "weight": c.weight}
                         for c in pc if c.competency_id in comps],
        "my": ({"enrollment_id": enr.id, "status": enr.status, "score": enr.score,
                "reviewer_note": enr.reviewer_note} if enr else None),
    }


@router.get("")
def list_projects(user: User | None = Depends(optional_user),
                  db: Session = Depends(get_db)):
    rows = db.scalars(select(Project).where(Project.status == "published")
                      .order_by(Project.id)).all()
    items = []
    for p in rows:
        counts = db.scalar(select(func.count(ProjectEnrollment.id))
                           .where(ProjectEnrollment.project_id == p.id)) or 0
        comps = db.scalars(select(ProjectCompetency)
                           .where(ProjectCompetency.project_id == p.id)).all()
        items.append({"id": p.id, "code": p.code, "title": p.title,
                      "subtitle": p.subtitle, "difficulty": p.difficulty,
                      "hours": p.hours, "emoji": p.emoji, "team_size": p.team_size,
                      "tags": [x for x in (p.tags or "").split(",") if x],
                      "comp_count": len(comps), "participants": counts})
    return {"items": items, "total": len(items)}


@router.get("/mine")
def my_projects(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(ProjectEnrollment, Project)
                      .join(Project, Project.id == ProjectEnrollment.project_id)
                      .where(ProjectEnrollment.user_id == user.id)
                      .order_by(ProjectEnrollment.id.desc())).all()
    return {"items": [{"project_id": p.id, "title": p.title, "emoji": p.emoji,
                       "status": e.status, "score": e.score,
                       "reviewer_note": e.reviewer_note} for e, p in rows]}


@router.get("/{project_id}")
def project_detail(project_id: int, user: User | None = Depends(optional_user),
                   db: Session = Depends(get_db)):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "项目不存在")
    return _project_view(db, p, user)


@router.post("/{project_id}/enroll", status_code=201)
def enroll(project_id: int, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "项目不存在")
    enr = db.scalar(select(ProjectEnrollment).where(
        ProjectEnrollment.project_id == project_id, ProjectEnrollment.user_id == user.id))
    if enr:
        return {"enrollment_id": enr.id, "status": enr.status}
    enr = ProjectEnrollment(user_id=user.id, project_id=project_id, status="joined")
    db.add(enr)
    db.commit()
    db.refresh(enr)
    return {"enrollment_id": enr.id, "status": "joined"}


@router.post("/{project_id}/submit")
def submit(project_id: int, body: SubmitIn, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    enr = db.scalar(select(ProjectEnrollment).where(
        ProjectEnrollment.project_id == project_id, ProjectEnrollment.user_id == user.id))
    if not enr:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "先报名项目")
    if enr.status == "approved":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "项目已通过，不能再提交")
    task = db.get(ProjectTask, body.task_id)
    if not task or task.project_id != project_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    if body.url and not body.url.startswith(("http://", "https://")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "链接需以 http(s) 开头")
    sub = db.scalar(select(ProjectSubmission).where(
        ProjectSubmission.enrollment_id == enr.id,
        ProjectSubmission.task_id == body.task_id))
    if sub:
        sub.content = body.content
        sub.url = body.url or None
        sub.status = "pending"
        sub.feedback = None
    else:
        db.add(ProjectSubmission(enrollment_id=enr.id, user_id=user.id,
                                 task_id=body.task_id, content=body.content,
                                 url=body.url or None))
    enr.status = "submitted"
    db.commit()
    return {"ok": True}


@router.get("/{project_id}/status")
def project_status(project_id: int, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    d = _project_view(db, db.get(Project, project_id), user)
    return {"my": d["my"], "tasks": [{"id": t["id"], "submissions": t["submissions"]}
                                     for t in d["tasks"]]}


# ---------- 教师端审核 ----------
@router.get("/admin/submissions")
def admin_submissions(status_filter: str = "pending",
                      user: User = Depends(current_user),
                      db: Session = Depends(get_db)):
    if user.role_code not in ("teacher", "admin"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "需要教师权限")
    stmt = select(ProjectSubmission).order_by(ProjectSubmission.id.desc())
    if status_filter:
        stmt = stmt.where(ProjectSubmission.status == status_filter)
    rows = db.scalars(stmt).all()
    users = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    projects = {p.id: p.title for p in db.scalars(select(Project)).all()}
    tasks = {t.id: t.title for t in db.scalars(select(ProjectTask)).all()}
    out = []
    for s in rows:
        enr = db.get(ProjectEnrollment, s.enrollment_id)
        out.append({"id": s.id, "user": users.get(s.user_id, ""),
                    "project": projects.get(enr.project_id, "") if enr else "",
                    "task": tasks.get(s.task_id, ""), "content": s.content,
                    "url": s.url, "status": s.status, "feedback": s.feedback,
                    "score": s.score})
    return {"items": out}


@router.patch("/admin/submissions/{submission_id}")
def review_submission(submission_id: int, body: ReviewIn,
                      user: User = Depends(current_user),
                      db: Session = Depends(get_db)):
    if user.role_code not in ("teacher", "admin"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "需要教师权限")
    if body.action not in ("approve", "reject"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "action 只能是 approve / reject")
    sub = db.get(ProjectSubmission, submission_id)
    if not sub:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "提交不存在")
    if sub.status != "pending":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "该提交已处理")
    enr = db.get(ProjectEnrollment, sub.enrollment_id)
    sub.status = "approved" if body.action == "approve" else "rejected"
    sub.feedback = body.feedback or None
    sub.score = body.score if body.action == "approve" else 0
    badges = []
    if body.action == "approve":
        enr.score = (enr.score or 0) + sub.score
    db.flush()

    all_tasks = [t.id for t in db.scalars(select(ProjectTask)
                                          .where(ProjectTask.project_id == enr.project_id)).all()]
    approved = {s.task_id for s in db.scalars(
        select(ProjectSubmission).where(ProjectSubmission.enrollment_id == enr.id,
                                        ProjectSubmission.status == "approved")).all()}
    if all_tasks and set(all_tasks) <= approved and enr.status != "approved":
        enr.status = "approved"
        p = db.get(Project, enr.project_id)
        student = db.get(User, enr.user_id)
        comps = competency_index(db)
        for pc in db.scalars(select(ProjectCompetency)
                             .where(ProjectCompetency.project_id == enr.project_id)).all():
            exist = db.scalar(select(Evidence).where(
                Evidence.user_id == enr.user_id,
                Evidence.competency_id == pc.competency_id,
                Evidence.source_type == "project", Evidence.source_id == enr.id))
            if exist:
                continue
            db.add(Evidence(user_id=enr.user_id, competency_id=pc.competency_id,
                            source_type="project", source_id=enr.id, weight=pc.weight,
                            note=f"项目实战：{p.title}", verified=1))
        gamify.award(db, student, 50, f"完成项目：{p.title}", "project")
        badges = issue_badges(db, student)
    db.commit()
    return {"ok": True, "status": sub.status, "enrollment": enr.status,
            "badges": badges}
