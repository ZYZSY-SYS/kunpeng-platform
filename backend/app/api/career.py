"""求职推荐：按能力匹配岗位，提炼优势与待补知识点。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import Job, User
from ..services.competency import (
    discipline_profile, job_match, score_map,
)
from .deps import current_user, get_db

router = APIRouter(prefix="/api/career", tags=["求职推荐"])

LEVEL = {"软件": "软件", "AI": "AI", "硬件": "硬件", "系统云": "系统云"}


@router.get("/recommend")
def recommend(user: User = Depends(current_user), db: Session = Depends(get_db)):
    scores = score_map(db, user.id)
    discs = discipline_profile(db, user)
    top_disc = sorted(discs, key=lambda x: -x["avg"])[:2]
    jobs = list(db.scalars(select(Job).where(Job.status == "open")).all())
    rows = []
    for j in jobs:
        m = job_match(db, user, j)
        met = [r for r in m["requirements"] if r["status"] == "已具备"]
        gaps = [r for r in m["requirements"] if r["status"] != "已具备"]
        gaps.sort(key=lambda r: r["have"] - r["required"])
        courses, seen = [], set()
        for c in m["gap_courses"]:
            cid = c.get("id")
            if cid in seen:
                continue
            seen.add(cid)
            courses.append(c)
        hours = sum(c.get("hours", 0) for c in courses)
        rows.append({
            "job_id": j.id, "title": j.title, "company": j.company, "city": j.city,
            "salary_min": j.salary_min, "salary_max": j.salary_max,
            "match": m["match"], "satisfied": m["satisfied"], "required": m["required"],
            "strengths": met[:3],
            "gaps": [{"code": g["code"], "title": g["title"],
                      "required": g["required"], "have": g["have"],
                      "status": g["status"]} for g in gaps],
            "courses": courses[:4], "hours": hours,
        })
    rows.sort(key=lambda x: (-x["match"], -x["satisfied"]))
    top = rows[:4]
    best = top[0] if top else None
    summary = ""
    if best:
        parts = []
        if best["strengths"]:
            parts.append("你的优势在 " + "、".join(x["title"] for x in best["strengths"]))
        if best["gaps"]:
            parts.append("面向「" + best["title"] + "」还需要补 " +
                         "、".join(f"{g['title']}（{g['have']}/{g['required']}）"
                                   for g in best["gaps"][:3]))
        if best["courses"]:
            parts.append("建议先学 " + "、".join("《" + c["title"] + "》" for c in best["courses"][:2]) +
                         f"，约 {best['hours']} 学时")
        summary = "；".join(parts) + "。"
    return {
        "strengths_direction": [{"discipline": d["discipline"], "avg": d["avg"],
                                 "coverage": d["coverage"]} for d in top_disc],
        "level": user.level, "goal": user.goal,
        "summary": summary, "items": top,
    }
