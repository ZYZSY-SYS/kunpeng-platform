"""学习目标：目标设定、成长概览、积分商城。"""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import (
    Badge, Enrollment, PathPlan, PathStep, PointLog, Redemption, Reward, User,
)
from ..seeddata import DISCIPLINES
from ..services import gamify
from ..services.competency import build_path, discipline_profile
from .deps import current_user, get_db

router = APIRouter(prefix="/api", tags=["学习目标与成长"])

GOALS = [
    {"code": "job", "name": "求职冲刺", "desc": "以岗位要求为目标，补齐能力差距"},
    {"code": "cert", "name": "考取认证", "desc": "按里程碑推进，拿证为主"},
    {"code": "switch", "name": "转岗转行", "desc": "从现有基础出发，系统补齐短板"},
    {"code": "interest", "name": "兴趣拓展", "desc": "轻松学，先建立体系感"},
    {"code": "contest", "name": "竞赛/毕设", "desc": "以项目交付为终点"},
]
GOAL_NAME = {g["code"]: g["name"] for g in GOALS}
LEVELS = [
    {"code": "beginner", "name": "零基础", "desc": "从入门课开始"},
    {"code": "foundation", "name": "有基础", "desc": "跳过导论，直接进阶"},
    {"code": "experienced", "name": "有项目经验", "desc": "以实战课和项目为主"},
]


class SetupIn(BaseModel):
    goal: str = Field(pattern="^(job|cert|switch|interest|contest)$")
    weekly_hours: int = Field(default=6, ge=1, le=40)
    level: str = Field(default="beginner", pattern="^(beginner|foundation|experienced)$")
    primary: str = "软件"
    secondary: list[str] = Field(default_factory=list)


class RedeemIn(BaseModel):
    reward_id: int


@router.get("/goals/options")
def options():
    return {"goals": GOALS, "levels": LEVELS, "disciplines": DISCIPLINES,
            "weekly_presets": [3, 5, 8, 12]}


@router.post("/goals/setup")
def setup_goal(body: SetupIn, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    user.goal = body.goal
    user.weekly_hours = body.weekly_hours
    user.level = body.level
    user.primary_discipline = body.primary
    valid = {d["code"] for d in DISCIPLINES}
    sec = [d for d in body.secondary if d in valid and d != body.primary]
    user.secondary = ",".join(dict.fromkeys(sec))
    db.flush()

    # 立刻给出一条可执行的路径（目标 → 第一周做什么）
    plan = build_path(db, user, "combo", 0, body.weekly_hours,
                      primary=body.primary, secondary=sec, depth_weight=70)
    row = PathPlan(user_id=user.id, target_type="combo", target_id=0, mode="combo",
                   primary_disc=body.primary,
                   secondary_disc=",".join(sec) if sec else None,
                   depth_weight=70, weekly_hours=body.weekly_hours,
                   total_weeks=plan["summary"]["total_weeks"],
                   payload=json.dumps(plan["summary"], ensure_ascii=False))
    db.add(row)
    db.flush()
    for s in plan["steps"]:
        db.add(PathStep(plan_id=row.id, order=s["order"], step_type=s["step_type"],
                        ref_id=s["ref_id"], weeks=s["weeks"], reason=s["reason"]))
    db.commit()

    first = next((s for s in plan["steps"] if s["step_type"] == "course"), None)
    return {"ok": True, "goal": body.goal, "goal_label": GOAL_NAME.get(body.goal, ""),
            "weekly_hours": body.weekly_hours, "total_weeks": plan["summary"]["total_weeks"],
            "steps_count": plan["summary"]["steps_count"], "plan_id": row.id,
            "first_step": first}


@router.get("/goals/overview")
def overview(user: User = Depends(current_user), db: Session = Depends(get_db)):
    checkin = gamify.daily_checkin(db, user)
    if checkin:
        db.commit()
    lv = gamify.level_progress(user.points or 0)
    week = gamify.week_minutes(db, user)
    today = gamify.today_minutes(db, user)
    weekly_target = max(30, (user.weekly_hours or 6) * 60)
    daily_target = round(weekly_target / 7)

    plan = db.scalar(select(PathPlan).where(PathPlan.user_id == user.id)
                     .order_by(PathPlan.id.desc()))
    plan_info = None
    if plan:
        steps = db.scalars(select(PathStep).where(PathStep.plan_id == plan.id)
                           .order_by(PathStep.order)).all()
        course_ids = [s.ref_id for s in steps if s.step_type == "course"]
        done = {e.course_id for e in db.scalars(select(Enrollment).where(
            Enrollment.user_id == user.id, Enrollment.status == "finished")).all()}
        completed = len([c for c in course_ids if c in done])
        summary = json.loads(plan.payload or "{}")
        plan_info = {"id": plan.id, "title": summary.get("target_title", "组合路径"),
                     "total_weeks": plan.total_weeks,
                     "steps": len(course_ids), "completed": completed,
                     "percent": round(completed / len(course_ids) * 100) if course_ids else 0,
                     "first_step": next(({"ref_id": s.ref_id, "title": s.reason,
                                          "step_type": s.step_type}
                                         for s in steps if s.step_type == "course"), None)}
    rewards = []
    for r in db.scalars(select(Reward).where(Reward.is_active == 1)
                        .order_by(Reward.cost)).all():
        owned = db.scalar(select(Redemption).where(
            Redemption.user_id == user.id, Redemption.reward_id == r.id)) is not None
        rewards.append({"id": r.id, "title": r.title, "desc": r.desc,
                        "cost": r.cost, "kind": r.kind, "owned": owned,
                        "affordable": (user.points or 0) >= r.cost})
    logs = db.scalars(select(PointLog).where(PointLog.user_id == user.id)
                      .order_by(PointLog.id.desc()).limit(10)).all()
    badge_count = len(db.scalars(select(Badge).where(Badge.user_id == user.id)).all())
    return {
        "user": {"name": user.real_name, "goal": user.goal,
                 "goal_label": GOAL_NAME.get(user.goal or "", "未设置"),
                 "weekly_hours": user.weekly_hours, "level": user.level,
                 "primary": user.primary_discipline,
                 "secondary": (user.secondary or "").split(",") if user.secondary else []},
        "gamify": {**lv, "points": user.points or 0,
                   "streak": user.streak or 0, "best_streak": user.best_streak or 0,
                   "checkin_points": gamify.DAILY_CHECKIN if checkin else 0,
                   "badges": badge_count},
        "today": {"minutes": today, "target": daily_target},
        "week": week, "weekly_target": weekly_target,
        "plan": plan_info,
        "rewards": rewards,
        "logs": [{"amount": l.amount, "reason": l.reason, "balance": l.balance,
                  "date": str(l.created_at)[:16]} for l in logs],
        "disciplines": discipline_profile(db, user),
    }


@router.post("/goals/redeem")
def redeem(body: RedeemIn, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    r = db.get(Reward, body.reward_id)
    if not r or not r.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "权益不存在")
    if db.scalar(select(Redemption).where(Redemption.user_id == user.id,
                                          Redemption.reward_id == r.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "已兑换过该权益")
    if (user.points or 0) < r.cost:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "积分不足")
    result = gamify.award(db, user, -r.cost, f"兑换：{r.title}", "redeem")
    db.add(Redemption(user_id=user.id, reward_id=r.id, cost=r.cost))
    db.commit()
    return {"ok": True, "points": result["points"], "level": result["level"],
            "reward": r.title}
