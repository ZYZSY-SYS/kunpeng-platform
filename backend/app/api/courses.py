"""课程资源与学习：选课、课时、完成 → 生成能力证据。"""
from __future__ import annotations

import datetime as dt
import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models.models import (
    CheckinSession, CourseAnnouncement, CourseCheckin, CourseVideo,
    Chapter, Course, CourseCompetency, CourseDiscipline, Enrollment, Favorite,
    Lesson, LessonProgress, Resource, Review, User,
)
from ..services import gamify
from ..services.competency import (
    competency_index, course_contributions, issue_badges, score_map,
    sync_course_evidence,
)
from .deps import current_user, get_db, optional_user

router = APIRouter(prefix="/api", tags=["课程与学习"])


def _lessons(db: Session, course_id: int) -> list[Lesson]:
    return list(db.scalars(select(Lesson).where(Lesson.course_id == course_id)
                           .order_by(Lesson.chapter_id, Lesson.sort)).all())


def _progress(db: Session, user_id: int, course_id: int) -> tuple[int, str]:
    lessons = _lessons(db, course_id)
    done = {r[0] for r in db.execute(select(LessonProgress.lesson_id).where(
        LessonProgress.user_id == user_id, LessonProgress.course_id == course_id)).all()}
    total = len(lessons)
    pct = round(len(done & {ls.id for ls in lessons}) / total * 100) if total else 0
    return pct, ("finished" if pct >= 100 else "learning")


def _card(db: Session, c: Course, user: User | None, comps: dict) -> dict:
    prog = None
    enrolled = False
    if user:
        enr = db.scalar(select(Enrollment).where(Enrollment.user_id == user.id,
                                                 Enrollment.course_id == c.id))
        if enr:
            enrolled = True
            prog = enr.progress
    contrib = course_contributions(db, c.id)
    discs = [d.discipline for d in db.scalars(
        select(CourseDiscipline).where(CourseDiscipline.course_id == c.id)).all()]
    return {
        "id": c.id, "code": c.code, "title": c.title, "subtitle": c.subtitle,
        "domain": c.domain, "kind": c.kind, "hours": c.hours,
        "course_level": c.course_level, "disciplines": discs,
        "emoji": c.emoji, "color_from": c.color_from, "color_to": c.color_to,
        "summary": c.summary, "status": c.status,
        "contributions": [{"code": comps[x.competency_id].code,
                           "title": comps[x.competency_id].title,
                           "discipline": comps[x.competency_id].discipline,
                           "domain": comps[x.competency_id].domain,
                           "weight": x.weight}
                          for x in contrib if x.competency_id in comps],
        "enrolled": enrolled, "progress": prog,
        "lesson_count": len(_lessons(db, c.id)),
    }


@router.get("/courses")
def list_courses(domain: str = "", kind: str = "", level: str = "", discipline: str = "",
                 q: str = Query(default="", max_length=60),
                 db: Session = Depends(get_db), user: User | None = Depends(optional_user)):
    stmt = select(Course).where(Course.status == "published")
    if domain:
        stmt = stmt.where(Course.domain == domain)
    if kind:
        stmt = stmt.where(Course.kind == kind)
    if level:
        stmt = stmt.where(Course.course_level == level)
    if discipline:
        ids = [r[0] for r in db.execute(
            select(CourseDiscipline.course_id)
            .where(CourseDiscipline.discipline == discipline)).all()]
        stmt = stmt.where(Course.id.in_(ids or [-1]))
    if q.strip():
        kw = f"%{q.strip()}%"
        stmt = stmt.where(or_(Course.code.like(kw), Course.title.like(kw),
                              Course.subtitle.like(kw), Course.summary.like(kw),
                              Course.tags.like(kw)))
    rows = db.scalars(stmt.order_by(Course.id)).all()
    comps = competency_index(db)
    domains = [{"code": r[0], "count": r[1]} for r in db.execute(
        select(Course.domain, func.count(Course.id))
        .where(Course.status == "published").group_by(Course.domain)).all()]
    levels = [{"code": r[0], "count": r[1]} for r in db.execute(
        select(Course.course_level, func.count(Course.id))
        .where(Course.status == "published").group_by(Course.course_level)).all()]
    discs = [{"code": r[0], "count": r[1]} for r in db.execute(
        select(CourseDiscipline.discipline, func.count(CourseDiscipline.id))
        .group_by(CourseDiscipline.discipline)).all()]
    return {"items": [_card(db, c, user, comps) for c in rows], "domains": domains,
            "levels": levels, "disciplines": discs}


@router.get("/courses/{cid}")
def course_detail(cid: int, db: Session = Depends(get_db),
                  user: User | None = Depends(optional_user)):
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    comps = competency_index(db)
    teacher = db.get(User, c.teacher_id) if c.teacher_id else None
    chapters = db.scalars(select(Chapter).where(Chapter.course_id == cid)
                          .order_by(Chapter.sort)).all()
    lessons = _lessons(db, cid)
    by_ch: dict[int, list] = {}
    for ls in lessons:
        by_ch.setdefault(ls.chapter_id, []).append(
            {"id": ls.id, "title": ls.title, "kind": ls.kind,
             "duration_min": ls.duration_min, "sort": ls.sort,
             "video_url": ls.video_url, "attachment_url": ls.attachment_url,
             "attachment_name": ls.attachment_name})
    enr = None
    learners = db.scalar(select(func.count(Enrollment.id))
                         .where(Enrollment.course_id == cid)) or 0
    if user:
        enr = db.scalar(select(Enrollment).where(Enrollment.user_id == user.id,
                                                 Enrollment.course_id == cid))
    reviews = db.scalars(select(Review).where(Review.course_id == cid)
                         .order_by(Review.id.desc()).limit(10)).all()
    names = {u.id: u.real_name for u in db.scalars(
        select(User).where(User.id.in_([r.user_id for r in reviews]))).all()} if reviews else {}
    return {
        "course": _card(db, c, user, comps),
        "teacher": {"name": teacher.real_name if teacher else "", "major": teacher.major if teacher else ""},
        "learners": learners,
        "chapters": [{"id": ch.id, "title": ch.title, "summary": ch.summary,
                      "lessons": by_ch.get(ch.id, [])} for ch in chapters],
        "enrolled": bool(enr), "progress": enr.progress if enr else 0,
        "last_lesson_id": enr.last_lesson_id if enr else None,
        "reviews": [{"user": names.get(r.user_id, "学员"), "rating": r.rating,
                     "content": r.content, "date": str(r.created_at)[:10]} for r in reviews],
    }


@router.post("/courses/{cid}/enroll")
def enroll(cid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = db.get(Course, cid)
    if not c or c.status != "published":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    enr = db.scalar(select(Enrollment).where(Enrollment.user_id == user.id,
                                             Enrollment.course_id == cid))
    if enr:
        return {"ok": True, "already": True, "last_lesson_id": enr.last_lesson_id,
                "progress": enr.progress}
    first = db.scalar(select(Lesson).where(Lesson.course_id == cid)
                      .order_by(Lesson.chapter_id, Lesson.sort))
    enr = Enrollment(user_id=user.id, course_id=cid, progress=0,
                     last_lesson_id=first.id if first else None)
    db.add(enr)
    db.commit()
    return {"ok": True, "already": False, "last_lesson_id": enr.last_lesson_id, "progress": 0}




def _ensure_enr(db: Session, user: User, course_id: int) -> Enrollment:
    enr = db.scalar(select(Enrollment).where(Enrollment.user_id == user.id,
                                             Enrollment.course_id == course_id))
    if enr:
        return enr
    first = db.scalar(select(Lesson).where(Lesson.course_id == course_id)
                      .order_by(Lesson.chapter_id, Lesson.sort))
    enr = Enrollment(user_id=user.id, course_id=course_id, progress=0,
                     last_lesson_id=first.id if first else None)
    db.add(enr)
    db.flush()
    return enr

@router.get("/lessons/{lesson_id}")
def lesson(lesson_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ls = db.get(Lesson, lesson_id)
    if not ls:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课时不存在")
    course = db.get(Course, ls.course_id)
    enr = _ensure_enr(db, user, ls.course_id)
    db.commit()
    lessons = _lessons(db, ls.course_id)
    idx = next((i for i, x in enumerate(lessons) if x.id == lesson_id), 0)
    done = db.scalar(select(LessonProgress).where(
        LessonProgress.user_id == user.id, LessonProgress.lesson_id == lesson_id)) is not None
    comps = competency_index(db)
    contrib = course_contributions(db, course.id)
    resources = []
    if contrib:
        rows = db.scalars(select(Resource).where(
            Resource.competency_id.in_([x.competency_id for x in contrib]))
            .order_by(Resource.competency_id, Resource.sort)).all()
        resources = [{"id": r.id, "title": r.title, "url": r.url, "kind": r.kind,
                      "provider": r.provider, "level": r.level, "note": r.note,
                      "competency": comps[r.competency_id].code if r.competency_id in comps else ""}
                     for r in rows[:6]]
    quiz = None
    if ls.quiz_json:
        try:
            quiz = json.loads(ls.quiz_json)
        except Exception:
            quiz = None
    sandbox = None
    if ls.sandbox_task_id:
        from .sandbox import TASK_MAP
        t = TASK_MAP.get(ls.sandbox_task_id)
        if t:
            sandbox = {"id": t["id"], "title": t["title"], "lang": t["lang"],
                       "desc": t["desc"], "starter": t["starter"]}
    return {
        "lesson": {"id": ls.id, "title": ls.title, "kind": ls.kind,
                   "duration_min": ls.duration_min, "content": ls.content,
                 "video_url": ls.video_url, "attachment_url": ls.attachment_url,
                 "attachment_name": ls.attachment_name, "done": done,
                 "quiz": quiz, "sandbox": sandbox},
        "course": {"id": course.id, "title": course.title, "emoji": course.emoji},
        "index": idx + 1, "total": len(lessons),
        "prev_id": lessons[idx - 1].id if idx > 0 else None,
        "next_id": lessons[idx + 1].id if idx + 1 < len(lessons) else None,
        "progress": enr.progress,
        "contributions": [{"code": comps[x.competency_id].code, "weight": x.weight}
                          for x in contrib if x.competency_id in comps],
        "resources": resources,
    }


@router.post("/lessons/{lesson_id}/complete")
def complete(lesson_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ls = db.get(Lesson, lesson_id)
    if not ls:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课时不存在")
    enr = _ensure_enr(db, user, ls.course_id)

    created = []
    before_points = user.points or 0
    if not db.scalar(select(LessonProgress).where(
            LessonProgress.user_id == user.id, LessonProgress.lesson_id == lesson_id)):
        db.add(LessonProgress(user_id=user.id, course_id=ls.course_id, lesson_id=lesson_id))
        db.flush()
        gamify.award(db, user, 10, "完成课时", "lesson")

    enr.last_lesson_id = lesson_id
    pct, status_ = _progress(db, user.id, ls.course_id)
    enr.progress = pct
    if pct >= 100:
        enr.status = "finished"
        enr.finished_at = enr.finished_at or dt.datetime.now()
        course = db.get(Course, ls.course_id)
        created = sync_course_evidence(db, user, course)
        if created:
            gamify.award(db, user, 30, "完成整门课程", "course")
    else:
        enr.status = "learning"
    db.commit()

    badges = issue_badges(db, user)
    db.commit()
    comps = competency_index(db)
    return {
        "progress": enr.progress,
        "status": enr.status,
        "evidence_created": [{"code": comps[e.competency_id].code, "weight": e.weight}
                             for e in created if e.competency_id in comps],
        "badges_earned": badges,
        "points": user.points,
        "points_gained": (user.points or 0) - before_points,
        "streak": user.streak or 0,
    }


class ReviewIn(BaseModel):
    rating: int = 5
    content: str = ""


@router.post("/courses/{cid}/reviews", status_code=201)
def add_review(cid: int, body: ReviewIn, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    if not db.get(Course, cid):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    if not db.scalar(select(Enrollment).where(Enrollment.user_id == user.id,
                                              Enrollment.course_id == cid)):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "选课后才能评价")
    if not 1 <= body.rating <= 5:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "评分需在 1-5 之间")
    db.add(Review(user_id=user.id, course_id=cid, rating=body.rating,
                  content=body.content.strip()[:500]))
    db.commit()
    return {"ok": True}


class FavIn(BaseModel):
    target_type: str
    target_id: int


@router.post("/favorites/toggle")
def toggle_fav(body: FavIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.target_type not in ("course", "job"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "类型不支持")
    exist = db.scalar(select(Favorite).where(
        Favorite.user_id == user.id, Favorite.target_type == body.target_type,
        Favorite.target_id == body.target_id))
    if exist:
        db.delete(exist)
        db.commit()
        return {"favorited": False}
    db.add(Favorite(user_id=user.id, target_type=body.target_type, target_id=body.target_id))
    db.commit()
    return {"favorited": True}

@router.get("/courses/{cid}/classroom")
def classroom(cid: int, user: User | None = Depends(optional_user),
              db: Session = Depends(get_db)):
    from datetime import datetime as _dt
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    teachers = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    anns = db.scalars(select(CourseAnnouncement).where(CourseAnnouncement.course_id == cid)
                      .order_by(CourseAnnouncement.id.desc())).all()
    chapters = db.scalars(select(Chapter).where(Chapter.course_id == cid)
                          .order_by(Chapter.sort)).all()
    lessons = []
    for ch in chapters:
        for l in db.scalars(select(Lesson).where(Lesson.chapter_id == ch.id)
                            .order_by(Lesson.sort)).all():
            lessons.append({"id": l.id, "title": l.title, "kind": l.kind,
                            "duration_min": l.duration_min, "chapter": ch.title})
    today = _dt.utcnow().strftime("%Y-%m-%d")
    mine = None
    if user:
        mine = db.scalar(select(CourseCheckin).where(
            CourseCheckin.course_id == cid, CourseCheckin.user_id == user.id,
            CourseCheckin.day == today))
    count = db.scalar(select(func.count(CourseCheckin.id)).where(
        CourseCheckin.course_id == cid, CourseCheckin.day == today)) or 0
    sess = db.scalar(select(CheckinSession).where(CheckinSession.course_id == cid,
                                                  CheckinSession.close_at > _dt.utcnow())
                     .order_by(CheckinSession.id.desc()))
    session = None
    if sess:
        session = {"mode": sess.mode, "code": sess.code, "location": sess.location or "",
                   "close_at": str(sess.close_at)[11:16],
                   "remaining": max(0, int((sess.close_at - _dt.utcnow()).total_seconds() // 60))}
    return {"course": {"id": c.id, "title": c.title, "hours": c.hours},
            "announcements": [{"id": a.id, "title": a.title, "content": a.content,
                               "scope": a.scope,
                               "teacher": teachers.get(a.teacher_id, "课程组"),
                               "created_at": str(a.created_at)[:16]} for a in anns],
            "lessons": lessons,
            "checkin": {"done": bool(mine), "count_today": count, "day": today,
                        "time": str(mine.created_at)[11:16] if mine else "",
                        "session": session}}


@router.post("/courses/{cid}/checkin")
def checkin(cid: int, code: str = "", user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    from datetime import datetime as _dt
    c = db.get(Course, cid)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    today = _dt.utcnow().strftime("%Y-%m-%d")
    row = db.scalar(select(CourseCheckin).where(
        CourseCheckin.course_id == cid, CourseCheckin.user_id == user.id,
        CourseCheckin.day == today))
    if row:
        return {"done": True, "already": True, "time": str(row.created_at)[11:16]}
    sess = db.scalar(select(CheckinSession).where(CheckinSession.course_id == cid)
                     .order_by(CheckinSession.id.desc()))
    if sess:
        if sess.close_at <= dt.datetime.utcnow():
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "本次签到已结束")
        if sess.mode == "qrcode" and (code or "").strip().upper() != sess.code:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "签到码不正确")
    row = CourseCheckin(course_id=cid, user_id=user.id, day=today)
    db.add(row)
    db.commit()
    db.refresh(row)
    count = db.scalar(select(func.count(CourseCheckin.id)).where(
        CourseCheckin.course_id == cid, CourseCheckin.day == today)) or 0
    return {"done": True, "already": False, "time": str(row.created_at)[11:16],
            "count_today": count}


@router.get("/videos")
def public_videos(db: Session = Depends(get_db)):
    teachers = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    rows = db.scalars(select(CourseVideo).order_by(CourseVideo.id.desc())).all()
    return {"items": [{"id": v.id, "title": v.title, "description": v.description or "",
                       "url": v.url, "teacher": teachers.get(v.teacher_id, "")}
                      for v in rows]}

class JoinCourseIn(BaseModel):
    code: str


@router.post("/courses/join")
def join_by_code(body: JoinCourseIn, user: User = Depends(current_user),
                 db: Session = Depends(get_db)):
    code = body.code.strip().upper()
    c = db.scalar(select(Course).where(Course.code == code))
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程代码不存在")
    if c.status != "published":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "课程尚未上架，暂不能加入")
    enr = db.scalar(select(Enrollment).where(Enrollment.user_id == user.id,
                                             Enrollment.course_id == c.id))
    if enr:
        return {"ok": True, "already": True, "course_id": c.id, "title": c.title}
    first = db.scalar(select(Lesson).where(Lesson.course_id == c.id)
                      .order_by(Lesson.chapter_id, Lesson.sort))
    enr = Enrollment(user_id=user.id, course_id=c.id, progress=0,
                     last_lesson_id=first.id if first else None)
    db.add(enr)
    db.commit()
    return {"ok": True, "already": False, "course_id": c.id, "title": c.title}
