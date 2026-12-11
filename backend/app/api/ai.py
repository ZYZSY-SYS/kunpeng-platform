"""AI 课程概括：从讲义/课时标题提炼要点（规则版，学习通式摘要）。"""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import Chapter, Course, CourseCompetency, Lesson, QuizQuestion, User
from ..services.competency import competency_index
from .deps import current_user, get_db

router = APIRouter(prefix="/api/ai", tags=["AI 概括"])

SPLIT = re.compile(r"(?<=[。！？；\n])")


def _sentences(text: str, limit: int = 6) -> list[str]:
    parts = [s.strip() for s in SPLIT.split(text or "") if len(s.strip()) >= 8]
    return parts[:limit]


def _keywords(text: str, n: int = 4) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9_.+-]{2,}", text or "")
    seen, out = set(), []
    for w in words:
        if w.lower() in seen:
            continue
        seen.add(w.lower())
        out.append(w)
        if len(out) >= n:
            break
    return out


@router.get("/lesson/{lesson_id}")
def lesson_summary(lesson_id: int, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    ls = db.get(Lesson, lesson_id)
    if not ls:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课时不存在")
    comps = competency_index(db)
    cids = [r.competency_id for r in db.scalars(
        select(CourseCompetency).where(CourseCompetency.course_id == ls.course_id)).all()]
    comp_titles = [comps[c].title for c in cids if c in comps][:3]
    sents = _sentences(ls.content or "")
    points = []
    if sents:
        points = sents[:3]
    else:
        points = [f"本节围绕「{ls.title}」展开。"]
    if comp_titles:
        points.append("涉及能力：" + "、".join(comp_titles) + "。")
    keywords = _keywords(ls.content or "")
    quiz = db.scalar(select(QuizQuestion).where(QuizQuestion.lesson_id == ls.id))
    one = f"一句话概括：本节讲「{ls.title}」，{('重点：' + '、'.join(keywords)) if keywords else '建议结合讲义与实验完成练习'}。"
    return {"lesson_id": ls.id, "title": ls.title, "summary": one,
            "points": points[:3], "keywords": keywords,
            "competencies": comp_titles,
            "has_quiz": bool(quiz),
            "tip": "学完后做一遍本节测验，错题会自动回到对应知识点。"}


@router.get("/course/{course_id}")
def course_summary(course_id: int, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    c = db.get(Course, course_id)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "课程不存在")
    chapters = list(db.scalars(select(Chapter).where(Chapter.course_id == c.id)
                               .order_by(Chapter.sort)).all())
    lessons = list(db.scalars(select(Lesson).where(Lesson.course_id == c.id)
                              .order_by(Lesson.chapter_id, Lesson.sort)).all())
    comps = competency_index(db)
    cids = [r.competency_id for r in db.scalars(
        select(CourseCompetency).where(CourseCompetency.course_id == c.id)).all()]
    comp_titles = [comps[x].title for x in cids if x in comps]
    by_ch: dict[int, list] = {}
    for ls in lessons:
        by_ch.setdefault(ls.chapter_id, []).append(ls)
    outline = []
    for ch in chapters:
        titles = [l.title for l in by_ch.get(ch.id, [])]
        outline.append({"chapter": ch.title, "lessons": titles,
                        "summary": "本章覆盖：" + "、".join(titles[:3]) if titles else ""})
    hours = c.hours or 0
    return {
        "course_id": c.id, "title": c.title,
        "intro": f"《{c.title}》共 {len(chapters)} 章 {len(lessons)} 节，约 {hours} 学时。"
                 + (f"学完可覆盖 {', '.join(comp_titles[:3])} 等能力项。" if comp_titles else ""),
        "outcomes": c.outcomes,
        "competencies": comp_titles,
        "outline": outline,
        "advice": "建议按章节顺序学：先看视频建立框架，再做实验，最后用测验检验；"
                  "每章结束回到知识链看是否点亮了对应能力。",
    }
