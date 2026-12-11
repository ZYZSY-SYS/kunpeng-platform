"""站内消息：学生 ↔ 老师 / 企业一对一沟通 + 学习提醒。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models.models import ClassMember, Conversation, LearningTask, Message, TaskSubmission, User
from .sandbox import TASK_MAP
from .deps import current_user, get_db

router = APIRouter(prefix="/api/messages", tags=["消息"])

ROLE_LABEL = {"student": "学生", "teacher": "讲师", "hr": "企业", "admin": "管理员"}
ALLOWED = {
    "student": ("teacher", "hr"),
    "teacher": ("student", "hr"),
    "hr": ("student", "teacher"),
}


def _pair(a: int, b: int) -> tuple[int, int]:
    return (a, b) if a < b else (b, a)


def _conv(db: Session, me: int, peer: int) -> Conversation:
    a, b = _pair(me, peer)
    c = db.scalar(select(Conversation).where(Conversation.user_a_id == a,
                                             Conversation.user_b_id == b))
    if not c:
        c = Conversation(user_a_id=a, user_b_id=b)
        db.add(c)
        db.flush()
    return c


def _allowed(me: User, peer: User) -> bool:
    if me.id == peer.id:
        return False
    if me.role_code == "admin":
        return peer.role_code != "admin"
    return peer.role_code in ALLOWED.get(me.role_code, ())


def _peer_card(db: Session, me: User, peer: User, conv: Conversation | None) -> dict:
    last = None
    unread = 0
    if conv:
        last = db.scalar(select(Message).where(Message.conversation_id == conv.id)
                         .order_by(Message.id.desc()))
        unread = db.scalar(select(func.count(Message.id)).where(
            Message.conversation_id == conv.id, Message.sender_id != me.id,
            Message.read_at.is_(None))) or 0
    return {"id": peer.id, "name": peer.real_name, "role": peer.role_code,
            "role_label": ROLE_LABEL.get(peer.role_code, peer.role_code),
            "org": peer.school or "",
            "last": last.content if last else "",
            "last_time": str(last.created_at)[:16] if last else "",
            "unread": unread}


@router.get("/contacts")
def contacts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    users = db.scalars(select(User).where(User.id != user.id)).all()
    rows = []
    for p in users:
        if not _allowed(user, p):
            continue
        a, b = _pair(user.id, p.id)
        conv = db.scalar(select(Conversation).where(Conversation.user_a_id == a,
                                                     Conversation.user_b_id == b))
        rows.append(_peer_card(db, user, p, conv))
    rows.sort(key=lambda x: (x["last_time"], x["name"]), reverse=True)
    unread = sum(x["unread"] for x in rows)
    return {"items": rows, "unread": unread}


@router.get("/unread")
def unread(user: User = Depends(current_user), db: Session = Depends(get_db)):
    convs = db.scalars(select(Conversation).where(or_(Conversation.user_a_id == user.id,
                                                      Conversation.user_b_id == user.id))).all()
    if not convs:
        return {"unread": 0}
    n = db.scalar(select(func.count(Message.id)).where(
        Message.conversation_id.in_([c.id for c in convs]),
        Message.sender_id != user.id, Message.read_at.is_(None))) or 0
    return {"unread": n}


@router.get("/reminders")
def reminders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    from ..models.models import Course, Enrollment, LearningTask, PlanTask, User as U

    tasks = db.scalars(select(PlanTask).where(PlanTask.user_id == user.id,
                                              PlanTask.done == 0)).all()
    today = datetime.utcnow().strftime("%Y-%m-%d")
    task_rows = [{"id": t.id, "title": t.title, "due_date": t.due_date or "",
                  "overdue": bool(t.due_date and t.due_date < today),
                  "week_no": t.week_no, "course_id": t.course_id,
                  "lesson_id": t.lesson_id} for t in tasks]
    rows = db.execute(select(Enrollment, Course).join(Course, Course.id == Enrollment.course_id)
                      .where(Enrollment.user_id == user.id,
                             Enrollment.progress < 100)).all()
    course_rows = [{"course_id": c.id, "title": c.title, "progress": e.progress}
                   for e, c in rows]

    names = {u.id: u.real_name for u in db.scalars(select(U)).all()}
    my_classes = {m.class_id for m in db.scalars(
        select(ClassMember).where(ClassMember.user_id == user.id)).all()}
    tts = db.scalars(select(LearningTask).where(or_(
        LearningTask.class_id.is_(None), LearningTask.class_id.in_(list(my_classes) or [-1])))
        .order_by(LearningTask.id.desc())).all()
    teacher_tasks = [{"id": t.id, "title": t.title, "description": t.description or "",
                      "due_date": t.due_date or "", "points": t.points,
                      "teacher": names.get(t.teacher_id, "老师"),
                      "overdue": bool(t.due_date and t.due_date < today)}
                     for t in tts]
    return {"tasks": task_rows, "courses": course_rows, "teacher_tasks": teacher_tasks,
            "count": len(task_rows) + len(course_rows) + len(teacher_tasks)}


@router.get("/{peer_id}")
def history(peer_id: int, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    peer = db.get(User, peer_id)
    if not peer or not _allowed(user, peer):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "联系人不存在")
    a, b = _pair(user.id, peer.id)
    conv = db.scalar(select(Conversation).where(Conversation.user_a_id == a,
                                                 Conversation.user_b_id == b))
    msgs = []
    if conv:
        for m in db.scalars(select(Message).where(Message.conversation_id == conv.id)
                            .order_by(Message.id)).all():
            if m.sender_id != user.id and m.read_at is None:
                m.read_at = datetime.utcnow()
            msgs.append({"id": m.id, "mine": m.sender_id == user.id,
                         "content": m.content,
                         "attachment_url": m.attachment_url or "",
                         "attachment_name": m.attachment_name or "",
                         "attachment_kind": m.attachment_kind or "",
                         "time": str(m.created_at)[:16]})
        db.commit()
    return {"peer": {"id": peer.id, "name": peer.real_name, "role": peer.role_code,
                     "role_label": ROLE_LABEL.get(peer.role_code, peer.role_code),
                     "org": peer.school or ""},
            "messages": msgs}


class MsgIn(BaseModel):
    content: str = ""
    attachment_url: str = ""
    attachment_name: str = ""
    attachment_kind: str = ""


@router.post("/{peer_id}")
def send(peer_id: int, body: MsgIn, user: User = Depends(current_user),
         db: Session = Depends(get_db)):
    peer = db.get(User, peer_id)
    if not peer or not _allowed(user, peer):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "联系人不存在")
    text = body.content.strip()
    if not text and not body.attachment_url:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "消息不能为空")
    conv = _conv(db, user.id, peer.id)
    m = Message(conversation_id=conv.id, sender_id=user.id,
                content=text or "[附件]",
                attachment_url=body.attachment_url or None,
                attachment_name=body.attachment_name or None,
                attachment_kind=body.attachment_kind or None)
    db.add(m)
    conv.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(m)
    return {"id": m.id, "content": m.content, "time": str(m.created_at)[:16]}

class SubmitIn(BaseModel):
    content: str = ""
    attachment_url: str = ""
    attachment_name: str = ""
    code: str = ""
    language: str = ""


@router.get("/tasks/submissions/mine")
def my_submissions(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(TaskSubmission).where(TaskSubmission.student_id == user.id)).all()
    return {"items": [{"task_id": r.task_id, "content": r.content or "",
                       "attachment_url": r.attachment_url or "",
                       "attachment_name": r.attachment_name or "",
                       "created_at": str(r.created_at)[:16]} for r in rows]}


@router.post("/tasks/{task_id}/submit")
def submit_task(task_id: int, body: SubmitIn, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    task = db.get(LearningTask, task_id)
    if not task:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    if user.role_code != "student":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "只有学生可以提交作业")
    text = body.content.strip()
    if not text and not body.attachment_url and not body.code.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "请填写内容、上传文件或提交代码")
    row = db.scalar(select(TaskSubmission).where(TaskSubmission.task_id == task_id,
                                                  TaskSubmission.student_id == user.id))
    if not row:
        row = TaskSubmission(task_id=task_id, student_id=user.id)
        db.add(row)
    row.content = text
    row.attachment_url = body.attachment_url or None
    row.attachment_name = body.attachment_name or None
    row.code = body.code or None
    row.language = body.language or None
    db.commit()
    db.refresh(row)
    return {"task_id": task_id, "content": row.content or "",
            "attachment_url": row.attachment_url or "", "ok": True}


@router.get("/tasks/{task_id}")
def task_detail(task_id: int, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    task = db.get(LearningTask, task_id)
    if not task:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    teacher = db.get(User, task.teacher_id)
    sub = db.scalar(select(TaskSubmission).where(TaskSubmission.task_id == task_id,
                                                 TaskSubmission.student_id == user.id))
    sandbox = None
    if task.kind == "code" and task.sandbox_task_id in TASK_MAP:
        t = TASK_MAP[task.sandbox_task_id]
        sandbox = {"id": t["id"], "title": t["title"], "lang": t["lang"],
                   "desc": t["desc"], "starter": t["starter"]}
    return {"task": {"id": task.id, "title": task.title,
                     "description": task.description or "",
                     "due_date": task.due_date or "", "points": task.points,
                     "kind": task.kind or "file", "sandbox_task_id": task.sandbox_task_id,
                     "teacher": teacher.real_name if teacher else "老师",
                     "class_id": task.class_id},
            "sandbox": sandbox,
            "submission": ({"id": sub.id, "content": sub.content or "",
                            "attachment_url": sub.attachment_url or "",
                            "attachment_name": sub.attachment_name or "",
                            "code": sub.code or "", "language": sub.language or "",
                            "score": sub.score, "comment": sub.comment or "",
                            "created_at": str(sub.created_at)[:16]} if sub else None)}
