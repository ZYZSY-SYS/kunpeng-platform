"""路径规划：生成、查询。"""
from __future__ import annotations

import datetime as dt
import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import PathPlan, PathStep, PlanTask, User
from ..services.competency import build_path
from .deps import current_user, get_db

router = APIRouter(prefix="/api/path", tags=["路径"])


class PathIn(BaseModel):
    target_type: str = Field(pattern="^(job|milestone|combo)$")
    target_id: int = 0
    weekly_hours: int = Field(default=6, ge=2, le=40)
    primary: str | None = None
    secondary: list[str] = Field(default_factory=list)
    depth_weight: int = Field(default=70, ge=10, le=90)


@router.post("")
def create_path(body: PathIn, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    try:
        plan = build_path(db, user, body.target_type, body.target_id,
                          body.weekly_hours, primary=body.primary,
                          secondary=body.secondary, depth_weight=body.depth_weight)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    row = PathPlan(user_id=user.id, target_type=body.target_type,
                   target_id=body.target_id,
                   mode=plan["summary"].get("mode", "single"),
                   primary_disc=body.primary,
                   secondary_disc=",".join(body.secondary) if body.secondary else None,
                   depth_weight=body.depth_weight,
                   weekly_hours=body.weekly_hours,
                   total_weeks=plan["summary"]["total_weeks"],
                   payload=json.dumps(plan["summary"], ensure_ascii=False))
    db.add(row)
    db.flush()
    for s in plan["steps"]:
        db.add(PathStep(plan_id=row.id, order=s["order"], step_type=s["step_type"],
                        ref_id=s["ref_id"], weeks=s["weeks"], reason=s["reason"]))
    # 按步骤生成周任务（站内待办）
    today = dt.date.today()
    for s in plan["steps"]:
        if s["step_type"] != "course":
            continue
        end = s.get("end_week", 1)
        db.add(PlanTask(user_id=user.id, plan_id=row.id, week_no=s.get("start_week", 1),
                        title=f"第 {s.get('start_week', 1)}-{end} 周：完成《{s['title']}》",
                        course_id=s["ref_id"],
                        due_date=(today + dt.timedelta(days=7 * end)).isoformat()))
    db.commit()
    plan["id"] = row.id
    return plan


@router.get("/latest")
def latest(user: User = Depends(current_user), db: Session = Depends(get_db)):
    plan = db.scalar(select(PathPlan).where(PathPlan.user_id == user.id)
                     .order_by(PathPlan.id.desc()))
    if not plan:
        return {"plan": None}
    steps = db.scalars(select(PathStep).where(PathStep.plan_id == plan.id)
                       .order_by(PathStep.order)).all()
    return {"plan": {
        "id": plan.id, "summary": json.loads(plan.payload or "{}"),
        "steps": [{"order": s.order, "step_type": s.step_type, "ref_id": s.ref_id,
                   "weeks": s.weeks, "reason": s.reason} for s in steps],
    }}


@router.get("/{plan_id}")
def get_plan(plan_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    plan = db.get(PathPlan, plan_id)
    if not plan or plan.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "路径不存在")
    steps = db.scalars(select(PathStep).where(PathStep.plan_id == plan_id)
                       .order_by(PathStep.order)).all()
    return {"plan": {"id": plan.id, "summary": json.loads(plan.payload or "{}"),
                     "steps": [{"order": s.order, "step_type": s.step_type,
                                "ref_id": s.ref_id, "weeks": s.weeks,
                                "reason": s.reason} for s in steps]}}
