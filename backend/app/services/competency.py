"""能力引擎：证据聚合、里程碑判定、岗位匹配、路径规划。

所有对外展示的分值/差值都由这里计算，保证"页面上每个数字都能反查到证据"。
"""
from __future__ import annotations

import json
import math
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import (
    Badge, Competency, CompetencyDep, Course, CourseCompetency, Enrollment,
    Evidence, Job, JobRequirement, Milestone, MilestoneRequirement, User,
)

CAP = 100


# ---------- 基础查询 ----------
def competency_index(db: Session) -> dict[int, Competency]:
    return {c.id: c for c in db.scalars(select(Competency)).all()}


def dep_map(db: Session) -> dict[int, list[int]]:
    """competency_id -> 前置能力 id 列表。"""
    out: dict[int, list[int]] = defaultdict(list)
    for d in db.scalars(select(CompetencyDep)).all():
        out[d.competency_id].append(d.requires_id)
    return out


def course_contributions(db: Session, course_id: int) -> list[CourseCompetency]:
    return list(db.scalars(
        select(CourseCompetency).where(CourseCompetency.course_id == course_id)).all())


def score_map(db: Session, user_id: int) -> dict[int, int]:
    """能力分数 = min(100, 证据权重和)。"""
    raw: dict[int, int] = defaultdict(int)
    for e in db.scalars(select(Evidence).where(Evidence.user_id == user_id)).all():
        raw[e.competency_id] += e.weight
    return {cid: min(CAP, w) for cid, w in raw.items()}


def level_of(score: int) -> str:
    if score >= 90:
        return "精通"
    if score >= 70:
        return "熟练"
    if score >= 40:
        return "入门"
    return "未具备"


# ---------- 证据 ----------
def sync_course_evidence(db: Session, user: User, course: Course) -> list[Evidence]:
    """课程完成时按贡献映射生成证据（幂等）。"""
    created: list[Evidence] = []
    for cc in course_contributions(db, course.id):
        exist = db.scalar(select(Evidence).where(
            Evidence.user_id == user.id, Evidence.competency_id == cc.competency_id,
            Evidence.source_type == "course", Evidence.source_id == course.id))
        if exist:
            continue
        ev = Evidence(user_id=user.id, competency_id=cc.competency_id,
                      source_type="course", source_id=course.id, weight=cc.weight,
                      note=f"完成课程《{course.title}》", verified=1)
        db.add(ev)
        created.append(ev)
    return created


def evidence_detail(db: Session, user_id: int, competency_ids: list[int] | None = None) -> list[dict]:
    stmt = select(Evidence).where(Evidence.user_id == user_id)
    if competency_ids:
        stmt = stmt.where(Evidence.competency_id.in_(competency_ids))
    rows = list(db.scalars(stmt.order_by(Evidence.id.desc())).all())
    course_ids = {e.source_id for e in rows if e.source_type == "course"}
    courses = {c.id: c.title for c in db.scalars(
        select(Course).where(Course.id.in_(course_ids))).all()} if course_ids else {}
    comps = competency_index(db)
    return [{
        "id": e.id, "competency": comps.get(e.competency_id).title if comps.get(e.competency_id) else "",
        "competency_code": comps.get(e.competency_id).code if comps.get(e.competency_id) else "",
        "source_type": e.source_type,
        "source": courses.get(e.source_id) or ("教师认定" if e.source_type == "manual" else f"{e.source_type}#{e.source_id}"),
        "weight": e.weight, "note": e.note, "verified": bool(e.verified),
        "created_at": str(e.created_at)[:10],
    } for e in rows]


# ---------- 里程碑 ----------
def milestone_requirements(db: Session, milestone_id: int) -> list[MilestoneRequirement]:
    return list(db.scalars(select(MilestoneRequirement).where(
        MilestoneRequirement.milestone_id == milestone_id)).all())


def milestone_status(db: Session, user: User | None = None) -> list[dict]:
    """user 为 None 时返回公开视图（分数全 0，便于未登录浏览）。"""
    scores = score_map(db, user.id) if user else {}
    comps = competency_index(db)
    badges = {b.milestone_id: b for b in db.scalars(
        select(Badge).where(Badge.user_id == user.id)).all()} if user else {}
    out = []
    for ms in db.scalars(select(Milestone).order_by(Milestone.id)).all():
        reqs = milestone_requirements(db, ms.id)
        items = []
        for r in reqs:
            c = comps.get(r.competency_id)
            have = scores.get(r.competency_id, 0)
            items.append({"code": c.code if c else "", "title": c.title if c else "",
                          "required": r.required_score, "have": have,
                          "met": have >= r.required_score})
        met = bool(items) and all(i["met"] for i in items)
        rate = round(sum(min(1.0, i["have"] / i["required"]) for i in items) / len(items) * 100) if items else 0
        out.append({
            "id": ms.id, "code": ms.code, "title": ms.title, "level": ms.level,
            "emoji": ms.emoji, "description": ms.description, "cert_hint": ms.cert_hint,
            "requirements": items, "achieved": met and ms.id in badges,
            "eligible": met, "progress": min(100, rate),
            "badge": ({"issued_at": str(badges[ms.id].issued_at)[:10],
                       "criteria": json.loads(badges[ms.id].criteria_snapshot or "{}")}
                      if ms.id in badges else None),
        })
    return out


def issue_badges(db: Session, user: User) -> list[dict]:
    """满足条件的里程碑自动发徽章（幂等）。"""
    newly = []
    comps = competency_index(db)
    for ms in milestone_status(db, user):
        if ms["eligible"] and not ms["badge"]:
            snapshot = {"achievement": ms["title"], "criteria": ms["requirements"],
                        "issuer": "鲲鹏创新人才培养平台", "issued": str(__import__("datetime").date.today())}
            b = Badge(user_id=user.id, milestone_id=ms["id"],
                      criteria_snapshot=json.dumps(snapshot, ensure_ascii=False))
            db.add(b)
            newly.append({"milestone": ms["title"], "badge_id": b.id})
    return newly


# ---------- 岗位匹配 ----------
def job_requirements(db: Session, job_id: int) -> list[JobRequirement]:
    return list(db.scalars(select(JobRequirement).where(JobRequirement.job_id == job_id)).all())


def job_match(db: Session, user: User | None, job: Job) -> dict:
    scores = score_map(db, user.id) if user else {}
    comps = competency_index(db)
    reqs = job_requirements(db, job.id)
    items, satisfied, partial = [], 0, 0
    missing_ids = []
    for r in reqs:
        c = comps.get(r.competency_id)
        have = scores.get(r.competency_id, 0)
        if have >= r.required_score:
            status, sat = "已具备", 1.0
            satisfied += 1
        elif have >= r.required_score * 0.7:
            status, sat = "接近", 0.5
            partial += 1
            missing_ids.append(r.competency_id)
        else:
            status, sat = "缺失", 0.0
            missing_ids.append(r.competency_id)
        items.append({"code": c.code if c else "", "title": c.title if c else "",
                      "required": r.required_score, "have": have,
                      "status": status, "satisfaction": sat})
    match = round(sum(i["satisfaction"] for i in items) / len(items) * 100) if items else 0
    gap_courses = _gap_courses(db, user, missing_ids) if user else []
    return {"job": job.title, "match": match, "required": len(items),
            "satisfied": satisfied, "partial": partial,
            "missing": len(items) - satisfied,
            "requirements": items, "gap_courses": gap_courses}


def _gap_courses(db: Session, user: User | None, competency_ids: list[int], limit: int = 2) -> list[dict]:
    if not user or not competency_ids:
        return []
    done = {e.course_id for e in db.scalars(select(Enrollment).where(
        Enrollment.user_id == user.id, Enrollment.status == "finished")).all()}
    rows = db.scalars(select(Course).where(Course.status == "published")).all()
    out = []
    for c in rows:
        if c.id in done:
            continue
        contrib = course_contributions(db, c.id)
        hit = [(cc.competency_id, cc.weight) for cc in contrib if cc.competency_id in competency_ids]
        if hit:
            out.append({"course_id": c.id, "title": c.title, "emoji": c.emoji,
                        "hours": c.hours, "covers": len(hit),
                        "weight": sum(w for _, w in hit)})
    out.sort(key=lambda x: (-x["weight"], x["hours"]))
    return out[:limit]


# ---------- 路径规划 ----------
def _dep_depth(db: Session, comp_id: int, deps: dict[int, list[int]],
               memo: dict[int, int] | None = None, stack: set[int] | None = None) -> int:
    memo = memo if memo is not None else {}
    stack = stack or set()
    if comp_id in memo:
        return memo[comp_id]
    if comp_id in stack:     # 环保护：数据错误时退化为 0
        return 0
    stack.add(comp_id)
    parents = deps.get(comp_id, [])
    depth = 0 if not parents else 1 + max(_dep_depth(db, p, deps, memo, stack) for p in parents)
    stack.discard(comp_id)
    memo[comp_id] = depth
    return depth


def target_needs(db: Session, target_type: str, target_id: int,
                 primary: str | None = None,
                 secondary: list[str] | None = None) -> dict:
    comps = competency_index(db)
    if target_type == "job":
        job = db.get(Job, target_id)
        if not job:
            raise ValueError("岗位不存在")
        reqs = job_requirements(db, job.id)
        needs = {r.competency_id: r.required_score for r in reqs}
        title, subtitle = job.title, f"{job.company} · {job.city}"
        level = ""
    elif target_type == "milestone":
        ms = db.get(Milestone, target_id)
        if not ms:
            raise ValueError("里程碑不存在")
        reqs = milestone_requirements(db, ms.id)
        needs = {r.competency_id: r.required_score for r in reqs}
        title, subtitle = ms.title, ms.description or ""
        level = ms.level
    elif target_type == "combo":
        if not primary:
            raise ValueError("组合路径需要选择主学科")
        all_comps = list(comps.values())
        covered = {cc[0] for cc in db.execute(
            select(CourseCompetency.competency_id).distinct()).all()}
        primary_comps = [c for c in all_comps
                         if c.discipline == primary and c.id in covered]
        if not primary_comps:
            raise ValueError("主学科下没有可学的能力项")
        sec_list = [d for d in (secondary or []) if d and d != primary]
        sec_comps = [c for c in all_comps
                     if c.discipline in sec_list and c.id in covered]
        needs = {c.id: 50 for c in primary_comps}
        for c in sec_comps:
            needs.setdefault(c.id, 40)
        title = f"{primary} 主修" + (f" + {'/'.join(sec_list)} 辅修" if sec_list else "")
        subtitle = f"主学科 {len(primary_comps)} 项达 50 分" + (
            f"，辅学科 {len(sec_comps)} 项达 40 分" if sec_comps else "")
        level = ""
    else:
        raise ValueError("target_type 只能是 job / milestone / combo")
    return {"needs": needs, "title": title, "subtitle": subtitle, "level": level,
            "competencies": {cid: comps[cid] for cid in needs if cid in comps}}


def build_path(db: Session, user: User, target_type: str, target_id: int,
               weekly_hours: int = 6, primary: str | None = None,
               secondary: list[str] | None = None, depth_weight: int = 70) -> dict:
    weekly_hours = max(1, min(40, weekly_hours))
    depth_weight = max(10, min(90, depth_weight))
    info = target_needs(db, target_type, target_id, primary, secondary)
    needs = info["needs"]
    have = score_map(db, user.id)
    gap = {cid: need - have.get(cid, 0) for cid, need in needs.items()
           if need > have.get(cid, 0)}
    comps_all = competency_index(db)

    def weight_of(cid: int) -> float:
        """主学科按深度权重、辅学科按广度权重计算收益。"""
        if target_type != "combo":
            return 1.0
        disc = comps_all[cid].discipline if cid in comps_all else ""
        return depth_weight / 100 if disc == primary else max(0.15, (100 - depth_weight) / 100)

    done = {e.course_id for e in db.scalars(select(Enrollment).where(
        Enrollment.user_id == user.id, Enrollment.status == "finished")).all()}
    courses = [c for c in db.scalars(
        select(Course).where(Course.status == "published")).all()]
    contribs = {c.id: course_contributions(db, c.id) for c in courses}

    remaining = dict(gap)
    chosen: list[dict] = []
    pool = [c for c in courses if c.id not in done
            and any(cc.competency_id in remaining for cc in contribs[c.id])]

    while remaining and pool:
        def benefit(c: Course) -> tuple[float, int]:
            gain = sum(min(cc.weight, remaining.get(cc.competency_id, 0)) * weight_of(cc.competency_id)
                       for cc in contribs[c.id] if cc.competency_id in remaining)
            return (gain / max(1, c.hours), gain)
        best = max(pool, key=benefit)
        ratio, gain = benefit(best)
        if gain <= 0:
            break
        covered = [(cc.competency_id, min(cc.weight, remaining.get(cc.competency_id, 0)))
                   for cc in contribs[best.id] if cc.competency_id in remaining]
        chosen.append({"course": best, "gain": gain, "covered": covered, "ratio": round(ratio, 2)})
        for cid, w in covered:
            remaining[cid] = max(0, remaining.get(cid, 0) - w)
            if remaining[cid] == 0:
                remaining.pop(cid, None)
        pool = [c for c in pool if c.id != best.id]

    deps = dep_map(db)
    comp_id_of_depth = {cid: _dep_depth(db, cid, deps) for cid in needs}
    for item in chosen:
        item["depth"] = max([comp_id_of_depth.get(cc.competency_id, 0)
                             for cc in contribs[item["course"].id]] or [0])
    chosen.sort(key=lambda x: (x["depth"], -x["ratio"]))

    comps = competency_index(db)
    steps, projected, week_cursor = [], dict(have), 1
    for i, item in enumerate(chosen, start=1):
        c = item["course"]
        weeks = max(1, math.ceil(c.hours / weekly_hours))
        names = []
        for cid, w in item["covered"]:
            projected[cid] = min(CAP, projected.get(cid, 0) + w)
            names.append(f"{comps[cid].code} +{w}")
        steps.append({
            "order": i, "step_type": "course", "ref_id": c.id, "title": c.title,
            "emoji": c.emoji, "hours": c.hours, "weeks": weeks,
            "start_week": week_cursor, "end_week": week_cursor + weeks - 1,
            "reason": "覆盖 " + "、".join(names) + f"，每课时收益 {item['ratio']}",
            "covers": [comps[cid].code for cid, _ in item["covered"]],
        })
        week_cursor += weeks

        # 里程碑检查点：本项目覆盖后新达成的里程碑
        hit = []
        for ms in db.scalars(select(Milestone)).all():
            reqs = milestone_requirements(db, ms.id)
            if not reqs:
                continue
            met_before = all(have.get(r.competency_id, 0) >= r.required_score for r in reqs)
            met_now = all(projected.get(r.competency_id, 0) >= r.required_score for r in reqs)
            if met_now and not met_before:
                hit.append(ms)
        for ms in hit:
            steps.append({"order": len(steps) + 1, "step_type": "milestone",
                          "ref_id": ms.id, "title": f"达成里程碑：{ms.title}",
                          "emoji": ms.emoji or "🏅", "hours": 0, "weeks": 0,
                          "start_week": week_cursor - 1, "end_week": week_cursor - 1,
                          "reason": "前置能力已满足", "covers": []})

    gaps_out = []
    for cid in needs:
        need = needs[cid]
        gaps_out.append({
            "code": comps[cid].code if cid in comps else "",
            "title": comps[cid].title if cid in comps else "",
            "discipline": comps[cid].discipline if cid in comps else "",
            "required": need, "have": have.get(cid, 0),
            "after": min(CAP, projected.get(cid, 0)),
            "met": projected.get(cid, 0) >= need,
        })

    total_weeks = week_cursor - 1
    reachable = all(g["met"] for g in gaps_out) if gaps_out else True
    summary = {
        "target_type": target_type, "target_id": target_id,
        "target_title": info["title"], "target_subtitle": info["subtitle"],
        "mode": "combo" if target_type == "combo" else "single",
        "primary": primary, "secondary": secondary or [],
        "depth_weight": depth_weight,
        "weekly_hours": weekly_hours, "total_weeks": total_weeks,
        "total_hours": sum(s["hours"] for s in steps),
        "steps_count": len([s for s in steps if s["step_type"] == "course"]),
        "reachable": reachable,
        "gaps": gaps_out,
        "note": ("按「课时 ÷ 每周投入」估算周次，未含复习与返工时间。"
                 if reachable else "当前课程库无法完全覆盖差距，需补充课程或调整目标。"),
    }
    return {"summary": summary, "steps": steps}


# ---------- 工作台 ----------
def radar(db: Session, user: User) -> list[dict]:
    scores = score_map(db, user.id)
    out = []
    for c in db.scalars(select(Competency).order_by(Competency.sort)).all():
        s = scores.get(c.id, 0)
        out.append({"id": c.id, "code": c.code, "domain": c.domain,
                    "discipline": c.discipline, "title": c.title,
                    "level": c.level, "score": s, "level_of": level_of(s)})
    return out


DISCIPLINES = ["软件", "AI", "硬件", "系统云"]


def discipline_profile(db: Session, user: User) -> list[dict]:
    """按学科聚合：平均分、熟练项、覆盖率（≥40 分的比例）。"""
    scores = score_map(db, user.id)
    comps = list(db.scalars(select(Competency)).all())
    out = []
    for d in DISCIPLINES:
        group = [c for c in comps if c.discipline == d]
        if not group:
            out.append({"discipline": d, "count": 0, "avg": 0, "strong": 0, "coverage": 0})
            continue
        vals = [scores.get(c.id, 0) for c in group]
        out.append({
            "discipline": d, "count": len(group),
            "avg": round(sum(vals) / len(vals)),
            "strong": sum(1 for v in vals if v >= 70),
            "coverage": round(sum(1 for v in vals if v >= 40) / len(vals) * 100),
        })
    return out


def cohort_compare(db: Session, user: User) -> dict:
    """我 vs 同届（其他学员）均值，按能力项与学科两个维度。"""
    students = list(db.scalars(select(User).where(User.role_code == "student")).all())
    scores = {u.id: score_map(db, u.id) for u in students}
    mine = scores.get(user.id, {})
    comps = list(db.scalars(select(Competency).order_by(Competency.sort)).all())

    items = []
    for c in comps:
        others = [s.get(c.id, 0) for uid, s in scores.items() if uid != user.id]
        avg = round(sum(others) / len(others)) if others else 0
        items.append({"code": c.code, "title": c.title, "discipline": c.discipline,
                      "mine": mine.get(c.id, 0), "cohort": avg,
                      "diff": mine.get(c.id, 0) - avg})

    by_disc = []
    for d in DISCIPLINES:
        group = [i for i in items if i["discipline"] == d]
        if not group:
            continue
        by_disc.append({
            "discipline": d,
            "mine": round(sum(i["mine"] for i in group) / len(group)),
            "cohort": round(sum(i["cohort"] for i in group) / len(group)),
        })
    return {"items": items, "disciplines": by_disc,
            "cohort_size": max(0, len(students) - 1)}


def next_actions(db: Session, user: User, limit: int = 3) -> list[dict]:
    """未完成课程里，按"能补的最大能力缺口"排序，给下一步建议。"""
    scores = score_map(db, user.id)
    done = {e.course_id for e in db.scalars(select(Enrollment).where(
        Enrollment.user_id == user.id, Enrollment.status == "finished")).all()}
    comps = competency_index(db)
    actions = []
    for c in db.scalars(select(Course).where(Course.status == "published")).all():
        if c.id in done:
            continue
        contrib = course_contributions(db, c.id)
        if not contrib:
            continue
        gain = sum(cc.weight for cc in contrib if scores.get(cc.competency_id, 0) < 70)
        if gain <= 0:
            continue
        best = max(contrib, key=lambda cc: (cc.weight, scores.get(cc.competency_id, 0)))
        actions.append({"course_id": c.id, "title": c.title, "emoji": c.emoji,
                        "hours": c.hours, "potential": gain,
                        "reason": f"可提升「{comps[best.competency_id].title}」+{best.weight} 分"
                                  if best.competency_id in comps else ""})
    actions.sort(key=lambda x: -x["potential"])
    return actions[:limit]
