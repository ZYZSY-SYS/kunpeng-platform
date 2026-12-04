"""成长体系：积分流水、等级、连续学习天数、每日签到。"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models.models import Lesson, LessonProgress, PointLog, User

LEVEL_STEP = 100
DAILY_CHECKIN = 5


def level_of(points: int) -> int:
    return points // LEVEL_STEP + 1


def level_progress(points: int) -> dict:
    lv = level_of(points)
    into = points - (lv - 1) * LEVEL_STEP
    return {"level": lv, "into": into, "need": LEVEL_STEP,
            "next_level_points": lv * LEVEL_STEP}


def _touch_streak(db: Session, user: User) -> dict:
    today = dt.date.today()
    today_s = today.isoformat()
    if user.last_active_on == today_s:
        return {"streak": user.streak, "changed": False}
    yesterday = (today - dt.timedelta(days=1)).isoformat()
    if user.last_active_on == yesterday:
        user.streak = (user.streak or 0) + 1
    else:
        user.streak = 1
    user.last_active_on = today_s
    user.best_streak = max(user.best_streak or 0, user.streak)
    return {"streak": user.streak, "changed": True}


def award(db: Session, user: User, amount: int, reason: str, source: str = "system") -> dict:
    streak = _touch_streak(db, user)
    user.points = max(0, (user.points or 0) + amount)
    db.add(PointLog(user_id=user.id, amount=amount, reason=reason,
                    source=source, balance=user.points))
    db.flush()
    return {"points": user.points, "level": level_of(user.points),
            "streak": streak["streak"], "streak_changed": streak["changed"]}


def daily_checkin(db: Session, user: User) -> dict | None:
    today = dt.date.today().isoformat()
    if user.last_active_on == today:
        return None
    return award(db, user, DAILY_CHECKIN, "每日登录签到", "checkin")


def week_minutes(db: Session, user: User) -> list[dict]:
    """最近 7 天每天的学习分钟数（用于目标页的周进度）。"""
    since = dt.datetime.now() - dt.timedelta(days=6)
    rows = db.execute(
        select(LessonProgress.done_at, Lesson.duration_min)
        .join(Lesson, Lesson.id == LessonProgress.lesson_id)
        .where(LessonProgress.user_id == user.id,
               LessonProgress.done_at >= since)).all()
    by_day: dict[str, int] = defaultdict(int)
    for done_at, minutes in rows:
        by_day[str(done_at)[:10]] += minutes or 0
    out = []
    for i in range(6, -1, -1):
        d = (dt.date.today() - dt.timedelta(days=i)).isoformat()
        out.append({"date": d, "minutes": by_day.get(d, 0)})
    return out


def today_minutes(db: Session, user: User) -> int:
    today = dt.date.today().isoformat()
    rows = db.execute(
        select(func.coalesce(func.sum(Lesson.duration_min), 0))
        .join(LessonProgress, LessonProgress.lesson_id == Lesson.id)
        .where(LessonProgress.user_id == user.id,
               func.date(LessonProgress.done_at) == today)).all()
    return int(rows[0][0] or 0) if rows else 0


def touch_login(db: Session, user: User) -> None:
    """只更新连续天数，不发积分（用于工作台浏览）。"""
    _touch_streak(db, user)
