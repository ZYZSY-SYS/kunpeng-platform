"""里程碑与徽章（支持未登录浏览公开视图）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..models.models import User
from ..services.competency import issue_badges, milestone_status
from .deps import current_user, get_db, optional_user

router = APIRouter(prefix="/api/milestones", tags=["里程碑"])


@router.get("")
def list_milestones(user: User | None = Depends(optional_user),
                    db: Session = Depends(get_db)):
    items = milestone_status(db, user)
    return {
        "items": items,
        "stats": {
            "total": len(items),
            "achieved": sum(1 for m in items if m["achieved"]),
            "closest": max(items, key=lambda m: m["progress"])["title"] if items else "",
        },
    }


@router.post("/check")
def check_badges(user: User = Depends(current_user), db: Session = Depends(get_db)):
    new = issue_badges(db, user)
    db.commit()
    return {"new_badges": new, "items": milestone_status(db, user)}
