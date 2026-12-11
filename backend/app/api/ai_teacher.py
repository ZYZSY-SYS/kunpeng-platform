"""教师端 AI 助手：学情分析、作业批改建议、课程简介生成（规则版）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models.models import (ClassGroup, ClassMember, Course, CourseCheckin, Enrollment,
                             LearningTask, TaskSubmission, User)
from .deps import get_db, require_roles

router = APIRouter(prefix="/api/admin/ai", tags=["教学AI"])
teacher_or_admin = require_roles("teacher", "admin")


@router.get("/class/{cid}")
def class_insight(cid: int, user: User = Depends(teacher_or_admin),
                  db: Session = Depends(get_db)):
    c = db.get(ClassGroup, cid)
    if not c or (user.role_code != "admin" and c.teacher_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "班级不存在")
    members = db.scalars(select(ClassMember).where(ClassMember.class_id == cid)).all()
    names = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    rows = []
    low, high = [], []
    for m in members:
        progress = 0
        if c.course_id:
            e = db.scalar(select(Enrollment).where(Enrollment.user_id == m.user_id,
                                                   Enrollment.course_id == c.course_id))
            progress = e.progress if e else 0
        rows.append({"name": names.get(m.user_id, ""), "progress": progress})
        if progress < 30:
            low.append(names.get(m.user_id, ""))
        if progress >= 70:
            high.append(names.get(m.user_id, ""))
    avg = round(sum(r["progress"] for r in rows) / len(rows)) if rows else 0

    tasks = db.scalars(select(LearningTask).where(LearningTask.class_id == cid)).all()
    total_slots = len(members) * len(tasks)
    subs = 0
    if tasks:
        subs = db.scalar(select(func.count(TaskSubmission.id)).where(
            TaskSubmission.task_id.in_([t.id for t in tasks]))) or 0
    submit_rate = round(subs / total_slots * 100) if total_slots else 0
    checkins = 0
    if c.course_id:
        checkins = db.scalar(select(func.count(CourseCheckin.id)).where(
            CourseCheckin.course_id == c.course_id,
            CourseCheckin.user_id.in_([m.user_id for m in members] or [-1]))) or 0
    check_rate = round(checkins / (len(members) * 5) * 100) if members else 0

    suggestions = []
    if not members:
        suggestions.append("班级还没有学员，先引导学生用课程代码加入。")
    if low:
        suggestions.append(f"有 {len(low)} 名学员进度低于 30%，建议单独提醒或发一条学习任务：{ '、'.join(low[:5]) }。")
    if submit_rate < 50 and tasks:
        suggestions.append("作业提交率偏低，建议在班级里发起一次作业提醒，并在课堂通知里说明截止时间。")
    if check_rate < 40 and c.course_id:
        suggestions.append("签到率偏低，可使用「发布 → 发起签到」提醒学员到课堂页签到。")
    if avg >= 60:
        suggestions.append("班级整体进度良好，可以安排一次综合实验或项目验收。")
    if not suggestions:
        suggestions.append("班级状态正常，保持当前节奏即可。")

    course = db.get(Course, c.course_id) if c.course_id else None
    course_title = course.title if course else ""
    if not c.course_id:
        progress_hint = "班级还没有绑定课程，绑定后可按课程给出上课进度建议。"
    elif avg < 30:
        progress_hint = f"课程《{course_title}》平均进度 {avg}%，建议从导论和基础章节开始，先安排一次环境准备实验。"
    elif avg < 70:
        progress_hint = f"课程《{course_title}》平均进度 {avg}%，建议按当前章节继续推进，并安排一次随堂实验或小测。"
    else:
        progress_hint = f"课程《{course_title}》平均进度 {avg}%，可以进入综合项目/验收阶段，安排作业讲评与答疑。"
    summary = (f"本班共 {len(members)} 名学员，平均进度 {avg}%；"
               f"已发布 {len(tasks)} 个作业，累计收到 {subs} 份提交（提交率约 {submit_rate}%）；"
               f"近期签到记录 {checkins} 次。"
               + (f" 进度领先：{'、'.join(high[:3])}。" if high else ""))
    return {"summary": summary, "progress_hint": progress_hint,
            "course": course_title,
            "suggestions": suggestions,
            "stats": {"members": len(members), "avg": avg, "tasks": len(tasks),
                      "submissions": subs, "submit_rate": submit_rate,
                      "checkins": checkins},
            "risks": [r for r in rows if r["progress"] < 30]}


class ReviewIn(BaseModel):
    task_title: str = ""
    content: str = ""
    attachment_name: str = ""
    due_date: str = ""
    code: str = ""
    language: str = ""
    kind: str = "file"


def _review_code(body: ReviewIn) -> dict:
    """按代码结构给出可解释的评分与评语。"""
    import re

    code = (body.code or "").strip()
    score = 60
    comments = []
    if body.language:
        comments.append(f"提交语言：{body.language}。")
    m = re.search(r"def\s+([A-Za-z_]\w*)\s*\(", code) or re.search(r"function\s+([A-Za-z_]\w*)\s*\(", code)
    if m:
        score += 8
        comments.append(f"已定义函数 `{m.group(1)}`，结构清晰。")
    else:
        score -= 10
        comments.append("没有看到函数定义，建议按题目要求封装成函数。")
    if re.search(r"\breturn\b", code):
        score += 6
    else:
        score -= 10
        comments.append("没有 return 返回值，只打印结果不符合函数题要求。")
    empty_guard = re.search(r"(if\s+not\s+\w+)|(len\(\w+\)\s*==\s*0)|(==\s*[\"']{2})", code)
    if empty_guard:
        score += 10
        comments.append("显式处理了空输入/边界情况。")
    else:
        score -= 4
        comments.append("未显式处理空字符串边界，建议补一个空输入用例。")
    if re.search(r"for\s+\w+\s+in\s+", code) or ".get(" in code or "defaultdict" in code:
        score += 6
        comments.append("使用一次遍历/字典统计，复杂度合理。")
    if "#" in code:
        score += 4
        comments.append("带注释，可读性较好。")
    if re.search(r"\.count\s*\(", code):
        score -= 6
        comments.append("用 count 对每个字符重复扫描，字符串长时是 O(n²)，建议改成一次遍历计数。")
    if re.search(r"print\s*\(", code) and not re.search(r"\breturn\b", code):
        score -= 6
        comments.append("当前以打印为主，缺少返回结果。")
    if len(code) < 40:
        score -= 5
        comments.append("代码较短，注意覆盖题目要求的全部情况。")
    score = max(35, min(96, score))
    grade = "优秀" if score >= 85 else "良好" if score >= 70 else "合格" if score >= 60 else "需完善"
    if grade in ("优秀", "良好"):
        next_step = "可以按分数给分，评语里点出优化点即可。"
    else:
        next_step = "建议退回补充边界处理或按题目重新实现后再评。"
    return {"score": score, "grade": grade, "comments": comments,
            "next_step": next_step, "task": body.task_title, "kind": "code"}


@router.post("/review")
def review(body: ReviewIn, user: User = Depends(teacher_or_admin)):
    if (body.code or "").strip():
        return _review_code(body)
    text = (body.content or "").strip()
    score = 55
    comments = []
    if len(text) >= 30:
        score += 15
        comments.append("说明较完整，能看出完成过程。")
    elif len(text) > 0:
        score += 5
        comments.append("有简单说明，但可以补充过程与结果。")
    else:
        comments.append("没有填写说明，建议要求学生补充完成情况。")
    keys = ["结果", "截图", "实验", "报告", "验证", "数据", "问题"]
    hit = [k for k in keys if k in text]
    if hit:
        score += min(12, len(hit) * 3)
        comments.append("提到了：" + "、".join(hit) + "，建议对照任务要求逐项核对。")
    if body.attachment_name:
        score += 10
        comments.append(f"已上传附件「{body.attachment_name}」，请抽查内容与结论是否一致。")
    elif body.kind != "code":
        comments.append("没有附件，如任务要求提交材料，建议退回补充。")
    if text and len(text) < 30 and not body.attachment_name:
        comments.append("文字与附件都较少，可要求重新提交。")
    score = max(0, min(100, score))
    grade = "优秀" if score >= 85 else "良好" if score >= 70 else "合格" if score >= 60 else "需完善"
    next_step = ("可以直接给分并写简短评语。" if score >= 70
                 else "建议退回补充材料或要求补充说明后再评。")
    return {"score": score, "grade": grade, "comments": comments,
            "next_step": next_step, "task": body.task_title, "kind": "file"}


class CoverIn(BaseModel):
    title: str
    domain: str = ""
    level: str = "入门"


@router.post("/course-cover")
def course_cover(body: CoverIn,
                 user: User = Depends(require_roles("teacher", "admin", "hr"))):
    title = body.title.strip()
    domain = body.domain or "通用"
    summary = (f"本课程围绕「{title}」展开，面向{body.level}学习者，"
               f"结合{domain}方向的真实场景，按章节课时组织内容：先建立整体认知，"
               f"再完成动手实验，最后通过综合任务检验掌握程度。")
    subtitle = f"{domain}方向 · {body.level} · 学练结合"
    outcomes = [f"理解 {title} 的核心概念与适用场景",
                f"完成 {domain} 方向的动手实验与排错",
                f"能独立产出可验收的练习成果"]
    return {"subtitle": subtitle, "summary": summary, "outcomes": outcomes}
