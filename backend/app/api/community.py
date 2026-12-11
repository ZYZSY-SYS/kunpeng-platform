"""知识圈：用户自建话题、发帖、评论（知识星球式社区）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models.models import Comment, Competency, Post, Topic, TopicMember, User
from ..services.competency import competency_index
from .deps import current_user, get_db

router = APIRouter(prefix="/api/community", tags=["知识圈"])


class TopicIn(BaseModel):
    title: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=300)
    emoji: str = Field(default="💡", max_length=8)
    competency_code: str = ""
    tags: str = Field(default="", max_length=120)


class PostIn(BaseModel):
    content: str = Field(min_length=2, max_length=3000)
    competency_code: str = ""


class CommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=500)


def _counts(db: Session, topic_id: int) -> tuple[int, int]:
    members = db.scalar(select(func.count(TopicMember.id))
                        .where(TopicMember.topic_id == topic_id)) or 0
    posts = db.scalar(select(func.count(Post.id))
                      .where(Post.topic_id == topic_id)) or 0
    return members, posts


def _joined(db: Session, topic_id: int, user: User) -> bool:
    return db.scalar(select(TopicMember).where(
        TopicMember.topic_id == topic_id, TopicMember.user_id == user.id)) is not None


@router.get("/topics")
def list_topics(q: str = Query(default="", max_length=60),
                db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = select(Topic).where(Topic.is_public == 1)
    if q.strip():
        kw = f"%{q.strip()}%"
        post_topics = [r[0] for r in db.execute(
            select(Post.topic_id).where(Post.content.like(kw)).distinct()).all()]
        stmt = stmt.where(or_(Topic.title.like(kw), Topic.description.like(kw),
                              Topic.tags.like(kw),
                              Topic.id.in_(post_topics or [-1])))
    rows = db.scalars(stmt.order_by(Topic.id.desc())).all()
    comps = competency_index(db)
    owners = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    items = []
    for t in rows:
        members, posts = _counts(db, t.id)
        items.append({
            "id": t.id, "title": t.title, "description": t.description,
            "emoji": t.emoji, "tags": [x for x in (t.tags or "").split(",") if x],
            "owner": owners.get(t.owner_id, ""), "members": members, "posts": posts,
            "joined": _joined(db, t.id, user),
            "competency": ({"code": comps[t.competency_id].code,
                            "title": comps[t.competency_id].title}
                           if t.competency_id in comps else None),
        })
    return {"items": items, "total": len(items)}


@router.post("/topics", status_code=201)
def create_topic(body: TopicIn, user: User = Depends(current_user),
                 db: Session = Depends(get_db)):
    comp = None
    if body.competency_code:
        comp = db.scalar(select(Competency).where(Competency.code == body.competency_code))
    t = Topic(owner_id=user.id, title=body.title, description=body.description or None,
              emoji=body.emoji or "💡", competency_id=comp.id if comp else None,
              tags=body.tags or None)
    db.add(t)
    db.flush()
    db.add(TopicMember(topic_id=t.id, user_id=user.id, role="owner"))
    db.commit()
    return {"id": t.id}


@router.get("/topics/{topic_id}")
def topic_detail(topic_id: int, db: Session = Depends(get_db),
                 user: User = Depends(current_user)):
    t = db.get(Topic, topic_id)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "话题不存在")
    comps = competency_index(db)
    owners = {u.id: u.real_name for u in db.scalars(select(User)).all()}
    posts = db.scalars(select(Post).where(Post.topic_id == topic_id)
                       .order_by(Post.id.desc())).all()
    comments: dict[int, list] = {}
    if posts:
        rows = db.scalars(select(Comment).where(Comment.post_id.in_([p.id for p in posts]))
                          .order_by(Comment.id)).all()
        for c in rows:
            comments.setdefault(c.post_id, []).append({
                "author": owners.get(c.author_id, ""), "content": c.content,
                "created_at": str(c.created_at)[:16]})
    members, post_count = _counts(db, topic_id)
    return {
        "topic": {"id": t.id, "title": t.title, "description": t.description,
                  "emoji": t.emoji, "owner": owners.get(t.owner_id, ""),
                  "tags": [x for x in (t.tags or "").split(",") if x],
                  "members": members, "posts": post_count,
                  "competency": ({"code": comps[t.competency_id].code,
                                  "title": comps[t.competency_id].title}
                                 if t.competency_id in comps else None),
                  "joined": _joined(db, topic_id, user)},
        "posts": [{"id": p.id, "author": owners.get(p.author_id, ""),
                   "content": p.content, "created_at": str(p.created_at)[:16],
                   "competency": (comps[p.competency_id].code
                                  if p.competency_id in comps else ""),
                   "comments": comments.get(p.id, [])} for p in posts],
    }


@router.post("/topics/{topic_id}/join")
def toggle_join(topic_id: int, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    t = db.get(Topic, topic_id)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "话题不存在")
    row = db.scalar(select(TopicMember).where(
        TopicMember.topic_id == topic_id, TopicMember.user_id == user.id))
    if row:
        if row.role == "owner":
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "圈主不能退出自己的话题")
        db.delete(row)
        db.commit()
        return {"joined": False}
    db.add(TopicMember(topic_id=topic_id, user_id=user.id))
    db.commit()
    return {"joined": True}


class AskIn(BaseModel):
    content: str = Field(min_length=2, max_length=500)
    post_ai: bool = False


@router.post("/ask")
def ask_ai(body: AskIn, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    from ..services.assistant import answer
    return answer(db, body.content)


@router.post("/topics/{topic_id}/posts", status_code=201)
def create_post(topic_id: int, body: PostIn, ask_ai: bool = False,
                user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    if not db.get(Topic, topic_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "话题不存在")
    if not _joined(db, topic_id, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "加入话题后才能发帖")
    comp = None
    if body.competency_code:
        comp = db.scalar(select(Competency).where(Competency.code == body.competency_code))
    p = Post(topic_id=topic_id, author_id=user.id, content=body.content,
             competency_id=comp.id if comp else None)
    db.add(p)
    db.flush()
    ai_reply = None
    if ask_ai:
        from ..services.assistant import answer
        bot = db.scalar(select(User).where(User.username == "ai_assistant"))
        if bot:
            res = answer(db, body.content)
            ai_reply = res["answer"]
            db.add(Comment(post_id=p.id, author_id=bot.id, content=ai_reply[:480]))
    db.commit()
    return {"id": p.id, "ai_reply": ai_reply}


@router.post("/posts/{post_id}/comments", status_code=201)
def add_comment(post_id: int, body: CommentIn, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    if not db.get(Post, post_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "帖子不存在")
    c = Comment(post_id=post_id, author_id=user.id, content=body.content)
    db.add(c)
    db.commit()
    return {"id": c.id}


@router.get("/my")
def my_topics(user: User = Depends(current_user), db: Session = Depends(get_db)):
    joined = [r[0] for r in db.execute(select(TopicMember.topic_id)
                                       .where(TopicMember.user_id == user.id)).all()]
    owned = [r[0] for r in db.execute(select(Topic.id)
                                      .where(Topic.owner_id == user.id)).all()]
    return {"joined": joined, "owned": owned}
