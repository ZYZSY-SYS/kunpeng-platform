"""证书与作品证据：学员提交，教师审核后计入能力分。"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import Certificate, Competency, Evidence, User
from ..services.competency import competency_index, issue_badges
from .deps import current_user, get_db

router = APIRouter(prefix="/api/certificates", tags=["证书与作品"])

KIND_LABEL = {"cert": "证书", "project": "作品", "paper": "报告"}


class CertIn(BaseModel):
    competency_code: str
    title: str = Field(min_length=2, max_length=120)
    url: str = Field(default="", max_length=300)
    kind: str = Field(default="cert", pattern="^(cert|project|paper)$")
    weight: int = Field(default=15, ge=5, le=30)
    note: str = Field(default="", max_length=300)


@router.get("/mine")
def my_certificates(user: User = Depends(current_user), db: Session = Depends(get_db)):
    comps = competency_index(db)
    rows = db.scalars(select(Certificate).where(Certificate.user_id == user.id)
                      .order_by(Certificate.id.desc())).all()
    return {"items": [{
        "id": c.id, "title": c.title, "url": c.url, "kind": c.kind,
        "kind_label": KIND_LABEL.get(c.kind, c.kind), "weight": c.weight,
        "status": c.status, "note": c.note, "reviewer_note": c.reviewer_note,
        "competency": ({"code": comps[c.competency_id].code,
                        "title": comps[c.competency_id].title}
                       if c.competency_id in comps else None),
        "created_at": str(c.created_at)[:10],
    } for c in rows]}


@router.post("", status_code=201)
def submit_certificate(body: CertIn, user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    comp = db.scalar(select(Competency).where(Competency.code == body.competency_code))
    if not comp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "能力项不存在")
    if body.url and not body.url.startswith(("http://", "https://")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "链接需以 http(s) 开头")
    row = Certificate(user_id=user.id, competency_id=comp.id, title=body.title,
                      url=body.url or None, kind=body.kind, weight=body.weight,
                      note=body.note or None, status="pending")
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": row.status}
