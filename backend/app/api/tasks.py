"""每周学习任务（站内待办与提醒）。"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import PlanTask, User
from .deps import current_user, get_db

router = APIRouter(prefix="/api/tasks", tags=["学习任务"])


@router.get("")
def list_tasks(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(PlanTask).where(PlanTask.user_id == user.id)
                      .order_by(PlanTask.done, PlanTask.due_date, PlanTask.id)).all()
    today = dt.date.today().isoformat()
    items = []
    for t in rows:
        overdue = bool(t.due_date and t.due_date < today and not t.done)
        items.append({"id": t.id, "week_no": t.week_no, "title": t.title,
                      "course_id": t.course_id, "lesson_id": t.lesson_id,
                      "due_date": t.due_date, "done": bool(t.done),
                      "overdue": overdue})
    pending = [i for i in items if not i["done"]]
    return {
        "items": items,
        "stats": {"total": len(items), "pending": len(pending),
                  "overdue": sum(1 for i in items if i["overdue"]),
                  "this_week": sum(1 for i in pending if i["week_no"] == 1)},
    }


@router.post("/{task_id}/done")
def finish_task(task_id: int, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    t = db.get(PlanTask, task_id)
    if not t or t.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    t.done = 0 if t.done else 1
    db.commit()
    return {"ok": True, "done": bool(t.done)}
