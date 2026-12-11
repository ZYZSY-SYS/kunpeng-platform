"""内置 Agent：全站上下文 + 检索/推荐/解释（规则版，不依赖大模型）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import (
    Certificate, Competency, CompetencyDep, Course, CourseCompetency, Job,
    Lesson, User,
)
from ..services.assistant import answer as kb_answer
from ..services.competency import competency_index, job_match, score_map
from .deps import current_user, get_db

router = APIRouter(prefix="/api/agent", tags=["内置 Agent"])


class AskIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    page: str = ""
    page_id: int = 0


def _next_steps(db: Session, user: User, limit: int = 3) -> list[dict]:
    comps = list(db.scalars(select(Competency).order_by(Competency.sort)).all())
    by_id = {c.id: c for c in comps}
    deps = db.scalars(select(CompetencyDep)).all()
    pre: dict[int, list[int]] = {}
    for d in deps:
        pre.setdefault(d.competency_id, []).append(d.requires_id)
    scores = score_map(db, user.id)
    out = []
    for c in comps:
        if scores.get(c.id, 0) >= 40:
            continue
        reqs = [scores.get(p, 0) >= 40 for p in pre.get(c.id, [])]
        if not all(reqs):
            continue
        course = db.scalar(
            select(Course).join(CourseCompetency, CourseCompetency.course_id == Course.id)
            .where(CourseCompetency.competency_id == c.id).limit(1))
        out.append({"code": c.code, "title": c.title, "score": scores.get(c.id, 0),
                    "course_id": course.id if course else 0,
                    "course": course.title if course else ""})
        if len(out) >= limit:
            break
    return out


def _page_context(db: Session, user: User, page: str, page_id: int) -> dict:
    if page == "lesson" and page_id:
        ls = db.get(Lesson, page_id)
        if ls:
            c = db.get(Course, ls.course_id)
            return {"title": "课时 · " + ls.title, "kind": "lesson",
                    "desc": f"属于《{c.title}》" if c else "",
                    "prompts": ["这节讲了什么", "我下一步学什么", "出 3 道自测题"]}
    if page == "course" and page_id:
        c = db.get(Course, page_id)
        if c:
            return {"title": "课程 · " + c.title, "kind": "course",
                    "desc": c.subtitle or "", "prompts": ["这门课能学到什么", "学完能做什么", "我下一步学什么"]}
    presets = {
        "career": ("求职推荐", "按你的能力分推荐岗位", ["我适合什么岗位", "我还差哪些能力", "怎么准备面试"]),
        "chain": ("知识链", "点亮前置才解锁后置", ["我下一步学什么", "怎么点亮知识点", "知识链怎么用"]),
        "goals": ("学习目标", "目标、积分与连续学习", ["我的目标是什么", "怎么拿积分", "推荐下一步"]),
        "jobs": ("岗位匹配", "岗位要求与我的差距", ["我适合什么岗位", "岗位要什么能力"]),
        "battle": ("刷题 PK", "随机题、限时对战", ["怎么玩 PK", "刷题有什么奖励"]),
        "projects": ("项目实战", "综合能力，交付物审核", ["项目怎么算通过", "项目能加能力分吗"]),
    }
    if page in presets:
        t, d, p = presets[page]
        return {"title": t, "kind": page, "desc": d, "prompts": p}
    return {"title": "平台助手", "kind": "home",
            "desc": "可以问我课程、路径、岗位、证书怎么用",
            "prompts": ["我下一步学什么", "怎么生成学习路径", "证书怎么获得"]}


@router.get("/context")
def context(page: str = "", page_id: int = 0, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    return _page_context(db, user, page, page_id)


def _actions(*pairs) -> list[dict]:
    return [{"label": l, "href": h} for l, h in pairs if l and h]


@router.post("/ask")
def ask(body: AskIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    msg = body.message.strip()
    ctx = _page_context(db, user, body.page, body.page_id)
    lower = msg.lower()

    if any(k in msg for k in ("下一步", "学什么", "推荐", "先学")):
        steps = _next_steps(db, user)
        if steps:
            lines = ["按你现在的进度，建议先点亮这几个能力点："]
            for s in steps:
                line = f"· {s['title']}（{s['score']} 分）"
                if s["course"]:
                    line += f" → 先学《{s['course']}》"
                lines.append(line)
            reply = "\n".join(lines)
            acts = _actions(("看知识链", "#/chain"), ("生成学习路径", "#/path"))
            if steps[0]["course_id"]:
                acts.insert(0, {"label": "去学《" + steps[0]["course"] + "》",
                                "href": "#/course/" + str(steps[0]["course_id"])})
            return {"reply": reply, "actions": acts, "context": ctx}
        return {"reply": "你的基础能力都已经点亮了。建议去刷题巩固、做项目或直接看求职推荐。",
                "actions": _actions(("刷题", "#/battle"), ("项目实战", "#/projects"), ("求职推荐", "#/career")),
                "context": ctx}

    if any(k in msg for k in ("路径", "路线", "怎么学")):
        return {"reply": "学习路径有两种入口：按岗位（企业技术路线）或按主/辅学科组合。"
                        "进入路径页选择目标、每周投入，系统会算出缺口、选课和周次，并拆成本周任务。",
                "actions": _actions(("去生成路径", "#/path"), ("看学习目标", "#/goals")),
                "context": ctx}

    if any(k in msg for k in ("证书", "认证")):
        return {"reply": "证书分两种：平台证书来自课程/能力证据（教师审核）；"
                        "企业证书由企业在招聘端签发，带企业名，进入能力档案。",
                "actions": _actions(("我的成果", "#/evidence"), ("能力档案", "#/profile")),
                "context": ctx}

    if any(k in msg for k in ("岗位", "求职", "面试", "适合")):
        jobs = list(db.scalars(select(Job).where(Job.status == "open")).all())
        scored = sorted(((job_match(db, user, j)["match"], j) for j in jobs),
                        key=lambda x: -x[0])[:1]
        if scored:
            m, j = scored[0]
            return {"reply": f"和你最匹配的是「{j.title}」（{j.company}），匹配度 {m}%。"
                             f"去求职推荐页可以看优势、缺口和建议课程。",
                    "actions": _actions(("求职推荐", "#/career"), ("看岗位", "#/jobs")),
                    "context": ctx}
        return {"reply": "暂时没有开放岗位。", "actions": _actions(("求职推荐", "#/career")), "context": ctx}

    res = kb_answer(db, msg)
    actions = _actions(("知识链", "#/chain"), ("求职推荐", "#/career"))
    if body.page == "lesson":
        actions.insert(0, {"label": "出 3 道自测题", "href": "#/lesson/" + str(body.page_id)})
    return {"reply": res["answer"], "actions": actions, "context": ctx,
            "related": res["related"]}


# ---------- 页面分析（只读，不执行动作） ----------
@router.get("/insight")
def insight(page: str = "", page_id: int = 0, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    from ..models.models import Enrollment, PathPlan, Project, ProjectEnrollment, PlanTask
    import json as _json

    scores = score_map(db, user.id)
    out = {"title": "页面分析", "summary": "", "bullets": [], "actions": [], "page": page}

    if page == "course" and page_id:
        c = db.get(Course, page_id)
        if c:
            enr = db.scalar(select(Enrollment).where(Enrollment.user_id == user.id,
                                                     Enrollment.course_id == c.id))
            contrib = db.scalars(select(CourseCompetency)
                                 .where(CourseCompetency.course_id == c.id)).all()
            titles = []
            comps = competency_index(db)
            for x in contrib[:3]:
                if x.competency_id in comps:
                    titles.append(f"{comps[x.competency_id].title} +{x.weight}")
            first = db.scalar(select(Lesson).where(Lesson.course_id == c.id)
                              .order_by(Lesson.chapter_id, Lesson.sort))
            out["title"] = "课程分析 · " + c.title
            out["summary"] = (f"已学 {enr.progress}%，共 {c.hours} 学时。" if enr
                              else f"还没开始，共 {c.hours} 学时。")
            out["bullets"] = [
                f"本课主要提升：{'、'.join(titles) if titles else '暂无能力映射'}",
                "建议顺序：先看视频建立框架 → 做实验 → 用测验检验",
                f"第一个课时：{first.title}" if first else "",
            ]
            out["bullets"] = [b for b in out["bullets"] if b]
            out["actions"] = [{"label": "开始/继续学习", "href": f"#/course/{c.id}"}]
    elif page == "lesson" and page_id:
        ls = db.get(Lesson, page_id)
        if ls:
            c = db.get(Course, ls.course_id)
            out["title"] = "课时分析 · " + ls.title
            out["summary"] = f"属于《{c.title}》，预计 {ls.duration_min} 分钟。" if c else ""
            out["bullets"] = [
                "先看 AI 摘要，知道本节 3 个要点",
                "看到关键操作时暂停，自己动手做一遍",
                "学完做本节测验，错题会回到对应知识点",
            ]
            out["actions"] = [{"label": "查看能力地图", "href": "#/competencies"}]
    elif page == "path":
        plan = db.scalar(select(PathPlan).where(PathPlan.user_id == user.id)
                         .order_by(PathPlan.id.desc()))
        if plan:
            summary = _json.loads(plan.payload or "{}")
            gaps = [g for g in summary.get("gaps", []) if not g.get("met")]
            out["title"] = "路径分析"
            out["summary"] = (f"目标：{summary.get('target_title', '')}，"
                              f"{plan.total_weeks} 周，每周 {plan.weekly_hours} 小时。")
            out["bullets"] = [
                f"还有 {len(gaps)} 项能力未达要求" if gaps else "当前路径能力缺口已覆盖",
                "按周次推进，别一次安排太多",
                "完成一门课后回来刷新缺口，路径会变准",
            ]
            out["actions"] = [{"label": "查看知识链", "href": "#/chain"}]
        else:
            out["title"] = "还没有学习路径"
            out["summary"] = "先选一个岗位或方向生成路径。"
            out["actions"] = [{"label": "生成路径", "href": "#/path"}]
    elif page == "goals":
        out["title"] = "目标分析"
        out["summary"] = f"当前目标：{user.goal or '未设置'}，每周投入 {user.weekly_hours or 6} 小时。"
        out["bullets"] = [
            f"已连续学习 {user.streak or 0} 天，积分 {user.points or 0}",
            "完成课时 +10、完成整门课 +30、测验通过 +10",
            "积分可以在积分商城换权益",
        ]
        out["actions"] = [{"label": "打开积分商城", "href": "#/goals"}]
    elif page == "chain":
        out["title"] = "知识链分析"
        out["summary"] = "按前置依赖点亮，前置没亮后置不会解锁。"
        out["bullets"] = [
            "优先点亮第 1 层，再做后面的",
            f"你已点亮 {sum(1 for v in scores.values() if v >= 40)} 项能力",
            "每点亮一项，岗位匹配和路径都会更新",
        ]
        out["actions"] = [{"label": "查看知识链", "href": "#/chain"}]
    elif page == "career":
        jobs = list(db.scalars(select(Job).where(Job.status == "open")).all())
        best = None
        for j in jobs:
            m = job_match(db, user, j)
            if not best or m["match"] > best[0]:
                best = (m["match"], j, m)
        if best:
            match, j, m = best
            gaps = [r for r in m["requirements"] if r["status"] != "已具备"]
            out["title"] = "求职分析"
            out["summary"] = f"最匹配「{j.title}」，匹配度 {match}%。"
            out["bullets"] = [
                f"已具备 {m['satisfied']} 项要求",
                "待补：" + "、".join(g["title"] for g in gaps[:2]) if gaps else "能力要求已满足",
                "先补缺口再投递，匹配度会明显上升",
            ]
            out["bullets"] = [b for b in out["bullets"] if b]
            out["actions"] = [{"label": "查看求职推荐", "href": "#/career"}]
    elif page == "projects" and page_id:
        p = db.get(Project, page_id)
        if p:
            enr = db.scalar(select(ProjectEnrollment).where(
                ProjectEnrollment.user_id == user.id,
                ProjectEnrollment.project_id == p.id))
            out["title"] = "项目分析 · " + p.title
            out["summary"] = f"状态：{enr.status if enr else '未报名'}，预计 {p.hours} 学时。"
            out["bullets"] = [
                "按任务逐项交付，老师逐项审核",
                "全部通过后自动生成项目证据并加 50 积分",
                "交付物写清做了什么、结果如何，比堆截图有用",
            ]
            out["actions"] = [{"label": "打开项目", "href": f"#/projects/{p.id}"}]
    else:
        out["title"] = "今日建议"
        out["summary"] = "可以问我：下一步学什么、岗位差什么、证书怎么拿。"
        out["bullets"] = ["先完成一个课时，保持连续学习", "有缺口先去知识链看哪项该点亮"]

    return out