"""工作台：一个页面回答"我现在在哪、下一步做什么"。"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models.models import (
    Badge, Certificate, Course, Enrollment, Job, Milestone, PlanTask, User,
)
from ..services import gamify
from ..services.competency import (
    discipline_profile, issue_badges, job_match, milestone_status, next_actions,
    radar, score_map,
)
from .deps import current_user, get_db

router = APIRouter(prefix="/api/workbench", tags=["工作台"])


@router.get("")
def workbench(user: User = Depends(current_user), db: Session = Depends(get_db)):
    checkin = gamify.daily_checkin(db, user)
    if checkin:
        db.commit()
    radar_items = radar(db, user)
    scores = score_map(db, user.id)
    ms = milestone_status(db, user)
    jobs = db.scalars(select(Job).where(Job.status == "open")).all()

    job_cards = []
    for j in jobs:
        m = job_match(db, user, j)
        job_cards.append({"id": j.id, "title": j.title, "company": j.company, "city": j.city,
                          "salary": f"{j.salary_min}-{j.salary_max}K",
                          "match": m["match"], "satisfied": m["satisfied"],
                          "required": m["required"]})
    job_cards.sort(key=lambda x: -x["match"])

    nearest = sorted([m for m in ms if not m["achieved"]], key=lambda m: -m["progress"])[:1]
    badges = db.scalars(select(Badge).where(Badge.user_id == user.id)).all()

    courses = []
    rows = db.execute(select(Enrollment, Course).join(Course, Course.id == Enrollment.course_id)
                      .where(Enrollment.user_id == user.id)
                      .order_by(Enrollment.id.desc()).limit(3)).all()
    for enr, c in rows:
        courses.append({"id": c.id, "title": c.title, "emoji": c.emoji,
                        "progress": enr.progress, "status": enr.status,
                        "last_lesson_id": enr.last_lesson_id})

    tasks = db.scalars(select(PlanTask).where(PlanTask.user_id == user.id,
                                              PlanTask.done == 0)
                       .order_by(PlanTask.due_date, PlanTask.id)).all()
    pending_certs = db.scalar(select(func.count(Certificate.id))
                              .where(Certificate.user_id == user.id,
                                     Certificate.status == "pending")) or 0
    return {
        "user": {"name": user.real_name, "school": user.school, "points": user.points,
                 "level": user.level, "primary": user.primary_discipline,
                 "secondary": (user.secondary or "").split(",") if user.secondary else []},
        "stats": {
            "avg_score": round(sum(i["score"] for i in radar_items) / len(radar_items)) if radar_items else 0,
            "strong": sum(1 for i in radar_items if i["score"] >= 70),
            "learning": sum(1 for c in courses if c["status"] == "learning"),
            "badges": len(badges),
            "finished_courses": len({e.course_id for e in db.scalars(
                select(Enrollment).where(Enrollment.user_id == user.id,
                                         Enrollment.status == "finished")).all()}),
        },
        "radar": radar_items,
        "disciplines": discipline_profile(db, user),
        "tasks": [{"id": t.id, "title": t.title, "week_no": t.week_no,
                   "due_date": t.due_date,
                   "overdue": bool(t.due_date and t.due_date < dt.date.today().isoformat())}
                  for t in tasks[:5]],
        "tasks_pending": len(tasks),
        "certificates_pending": pending_certs,
        "gamify": {**gamify.level_progress(user.points or 0),
                   "points": user.points or 0, "streak": user.streak or 0,
                   "best_streak": user.best_streak or 0,
                   "checkin_points": gamify.DAILY_CHECKIN if checkin else 0},
        "nearest_milestone": nearest[0] if nearest else None,
        "milestones": [{"id": m["id"], "title": m["title"], "progress": m["progress"],
                        "achieved": m["achieved"], "emoji": m["emoji"]} for m in ms],
        "jobs": job_cards[:3],
        "next_actions": next_actions(db, user, 3),
        "courses": courses,
    }
