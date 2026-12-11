"""知识链：前置依赖图 + 点亮状态（点亮前置才解锁下一个）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import (
    Competency, CompetencyDep, Course, CourseCompetency, CourseDiscipline, Lesson, User,
)
from ..services.competency import score_map
from .deps import current_user, get_db

router = APIRouter(prefix="/api/chain", tags=["知识链"])

LIT = 40


@router.get("")
def chain(user: User = Depends(current_user), db: Session = Depends(get_db)):
    comps = list(db.scalars(select(Competency).order_by(Competency.sort)).all())
    by_id = {c.id: c for c in comps}
    deps = db.scalars(select(CompetencyDep)).all()
    prereq: dict[int, list[int]] = {}
    for d in deps:
        prereq.setdefault(d.competency_id, []).append(d.requires_id)
    scores = score_map(db, user.id)

    course_rows = db.execute(
        select(CourseCompetency.competency_id, Course)
        .join(Course, Course.id == CourseCompetency.course_id)).all()
    courses: dict[int, list] = {}
    for cid, c in course_rows:
        courses.setdefault(cid, []).append({"id": c.id, "title": c.title,
                                            "level": c.course_level})
    # 每项能力的第一节可学课时（已发布课程）
    first_lesson: dict[int, dict] = {}
    published = {c["id"] for lst in courses.values() for c in lst}
    if published:
        rows = db.execute(
            select(Lesson.course_id, Lesson.id, Lesson.title)
            .where(Lesson.course_id.in_(published)).order_by(Lesson.course_id, Lesson.id)).all()
        by_course: dict[int, dict] = {}
        for cid, lid, title in rows:
            by_course.setdefault(cid, {"id": lid, "title": title})
        for comp_id, lst in courses.items():
            for c in lst:
                if c["id"] in by_course:
                    first_lesson[comp_id] = {"lesson_id": by_course[c["id"]]["id"],
                                             "lesson_title": by_course[c["id"]]["title"],
                                             "course_id": c["id"], "course_title": c["title"]}
                    break
    disc_rows = db.execute(select(CourseDiscipline.course_id, CourseDiscipline.discipline)).all()
    cdisc: dict[int, list] = {}
    for cid, d in disc_rows:
        cdisc.setdefault(cid, []).append(d)

    depth: dict[int, int] = {}

    def dep_depth(cid: int, stack: set[int] | None = None) -> int:
        if cid in depth:
            return depth[cid]
        stack = stack or set()
        if cid in stack:
            return 0
        stack.add(cid)
        d = 0 if not prereq.get(cid) else 1 + max(dep_depth(p, stack) for p in prereq[cid])
        depth[cid] = d
        return d

    nodes = []
    for c in comps:
        dep_depth(c.id)
        s = scores.get(c.id, 0)
        pre = []
        for pid in prereq.get(c.id, []):
            pc = by_id.get(pid)
            if not pc:
                continue
            pre.append({"code": pc.code, "title": pc.title,
                        "score": scores.get(pid, 0),
                        "lit": scores.get(pid, 0) >= LIT})
        lit = s >= LIT
        can = (not lit) and all(p["lit"] for p in pre)
        nodes.append({
            "code": c.code, "title": c.title, "discipline": c.discipline,
            "level": c.level, "desc": c.description, "score": s, "depth": depth[c.id],
            "state": "lit" if lit else ("open" if can else "locked"),
            "prereqs": pre, "courses": courses.get(c.id, [])[:3],
            "learn": first_lesson.get(c.id),
        })
    nodes.sort(key=lambda n: (n["depth"], n["code"]))
    lit_count = sum(1 for n in nodes if n["state"] == "lit")
    open_nodes = [n for n in nodes if n["state"] == "open"]
    return {"nodes": nodes, "threshold": LIT,
            "stats": {"total": len(nodes), "lit": lit_count,
                      "open": len(open_nodes),
                      "locked": len(nodes) - lit_count - len(open_nodes)},
            "next": sorted(open_nodes, key=lambda n: n["depth"])[:3]}
