"""企业 AI 面试邀请链接：创建、列表、候选人打开与开始。"""
from __future__ import annotations

import datetime as dt
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import InterviewInvite, Job, User
from ..services import interview as svc
from .deps import current_user, get_db, require_roles

router = APIRouter(prefix="/api", tags=["AI 面试邀请"])


class InviteIn(BaseModel):
    job_id: int | None = None
    direction: str = "network"
    days: int = 7
    title: str = "企业 AI 面试"
    candidate_id: int | None = None


def _row(inv: InterviewInvite, db: Session) -> dict:
    job = db.get(Job, inv.job_id) if inv.job_id else None
    cand = db.get(User, inv.candidate_id) if inv.candidate_id else None
    return {"id": inv.id, "token": inv.token,
            "job_id": inv.job_id, "job": job.title if job else "",
            "company": job.company if job else "",
            "direction": inv.direction,
            "direction_label": next((d["label"] for d in svc.DIRECTIONS
                                     if d["key"] == inv.direction), inv.direction),
            "title": inv.title, "status": inv.status,
            "candidate": cand.real_name if cand else "",
            "used_at": str(inv.used_at)[:16] if inv.used_at else "",
            "expires_at": str(inv.expires_at)[:16] if inv.expires_at else "",
            "created_at": str(inv.created_at)[:16]}


@router.post("/admin/interview-invites", status_code=201)
def create_invite(body: InviteIn,
                  user: User = Depends(require_roles("teacher", "admin", "hr")),
                  db: Session = Depends(get_db)):
    if body.direction not in {d["key"] for d in svc.DIRECTIONS}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "方向不正确")
    if body.job_id is not None and not db.get(Job, body.job_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位不存在")
    inv = InterviewInvite(
        token=uuid.uuid4().hex[:12], job_id=body.job_id,
        direction=body.direction, title=body.title or "企业 AI 面试",
        created_by=user.id,
        expires_at=(dt.datetime.utcnow() + dt.timedelta(days=max(1, min(30, body.days)))))
    db.add(inv)
    db.commit()
    db.refresh(inv)
    link = f"/#/interview?invite={inv.token}&direction={inv.direction}"
    if inv.job_id:
        link += f"&job={inv.job_id}"
    sent_to = ""
    if body.candidate_id:
        cand = db.get(User, body.candidate_id)
        if cand and cand.role_code == "student":
            from .messages import _conv
            from ..models.models import Message
            conv = _conv(db, user.id, cand.id)
            db.add(Message(conversation_id=conv.id, sender_id=user.id,
                           content=(f"邀请你参加「{inv.title}」AI 面试（{_row(inv, db)['direction_label']}），"
                                    f"有效期至 {str(inv.expires_at)[:16]}。点击下方链接开始面试。"),
                           attachment_url=link, attachment_name="AI 面试链接",
                           attachment_kind="link"))
            conv.updated_at = dt.datetime.utcnow()
            db.commit()
            sent_to = cand.real_name
    return {**_row(inv, db), "link": link, "sent_to": sent_to}


@router.get("/admin/interview-invites")
def list_invites(user: User = Depends(require_roles("teacher", "admin", "hr")),
                 db: Session = Depends(get_db)):
    rows = db.scalars(select(InterviewInvite).order_by(InterviewInvite.id.desc())).all()
    return {"items": [_row(x, db) for x in rows]}


@router.get("/interview/invites")
def my_open_invites(user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    rows = db.scalars(select(InterviewInvite)
                      .where(InterviewInvite.status == "open")
                      .order_by(InterviewInvite.id.desc())).all()
    return {"items": [_row(x, db) for x in rows]}


@router.get("/interview/invite/{token}")
def get_invite(token: str, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    inv = db.scalar(select(InterviewInvite).where(InterviewInvite.token == token))
    if not inv:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "邀请链接不存在")
    return _row(inv, db)


@router.post("/interview/invite/{token}/start", status_code=201)
def start_invite(token: str, user: User = Depends(current_user),
                 db: Session = Depends(get_db)):
    inv = db.scalar(select(InterviewInvite).where(InterviewInvite.token == token))
    if not inv:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "邀请链接不存在")
    if inv.status != "open":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "该邀请已被使用或已关闭")
    now = dt.datetime.utcnow()
    if inv.expires_at and inv.expires_at < now:
        inv.status = "expired"
        db.commit()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "该邀请已过期")
    s = svc.start(db, user, inv.job_id, inv.direction)
    inv.status = "used"
    inv.candidate_id = user.id
    inv.used_at = now
    db.commit()
    # 复用 interview._state 的结构
    from .interview import _state
    return _state(db, s)
