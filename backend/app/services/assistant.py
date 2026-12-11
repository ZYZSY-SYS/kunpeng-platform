"""AI 助教（规则版）：基于课程/能力知识库回答，并找回相似讨论。"""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import Competency, Course, Lesson, Post, Topic

STOP = set("的了是在和与及或我你他她它们这那怎么什么如何为什么可以但是所以就也都很更要把被让给对从到为以及一个一些这个那个问题请问谢谢")


def _tokens(text: str) -> set[str]:
    text = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]+", " ", text or "")
    out = set()
    for word in text.split():
        w = word.lower()
        if len(w) >= 2 and not w.isdigit():
            out.add(w)
            for i in range(len(w) - 1):
                out.add(w[i:i + 2])
    return {t for t in out if t not in STOP}


def _snippets(db: Session) -> list[dict]:
    items = []
    for c in db.scalars(select(Competency)).all():
        items.append({"source": "能力项", "ref": c.code, "title": c.title,
                      "text": f"{c.title}：{c.description or ''}", "link": "#/competencies"})
    for c in db.scalars(select(Course)).all():
        items.append({"source": "课程", "ref": c.code, "title": c.title,
                      "text": f"{c.title}：{c.summary or ''} {c.outcomes or ''}".strip(),
                      "link": f"#/course/{c.id}"})
    for ls in db.scalars(select(Lesson).where(Lesson.content.is_not(None))).all():
        items.append({"source": "课时", "ref": f"L{ls.id}", "title": ls.title,
                      "text": (ls.content or "")[:160], "link": "#/lesson/" + str(ls.id)})
    return items


def _related(db: Session, q: str, tokens: set[str]) -> list[dict]:
    out = []
    for p in db.scalars(select(Post).order_by(Post.id.desc()).limit(80)).all():
        t = _tokens(p.content)
        hit = len(tokens & t)
        if hit >= 2:
            topic = db.get(Topic, p.topic_id)
            out.append({"post_id": p.id, "topic_id": p.topic_id,
                        "topic": topic.title if topic else "",
                        "excerpt": p.content[:80], "score": hit})
    out.sort(key=lambda x: -x["score"])
    seen, uniq = set(), []
    for x in out:
        if x["post_id"] in seen:
            continue
        seen.add(x["post_id"])
        uniq.append(x)
    return uniq[:3]


def answer(db: Session, question: str) -> dict:
    tokens = _tokens(question)
    scored = []
    for s in _snippets(db):
        overlap = len(tokens & _tokens(s["title"] + " " + s["text"]))
        if overlap:
            scored.append((overlap, s))
    scored.sort(key=lambda x: -x[0])
    top = [s for _, s in scored[:2]]
    related = _related(db, question, tokens)

    if not top:
        body = ("这个问题我暂时没有在课程库里找到直接对应的内容。"
                "建议把关键词换成具体的技术名词（如 openEuler、迁移、索引、RAID），"
                "或者到「能力地图」按方向找对应能力项。")
    else:
        lines = [f"关于「{question.strip()[:40]}」，课程库里相关的知识点有："]
        for s in top:
            lines.append(f"· [{s['source']}] {s['title']} — {s['text'][:120]}")
        body = "\n".join(lines)
        links = [s["link"] for s in top if s["link"]]
        if links:
            body += "\n\n可以直接看：" + "、".join(links)

    if related:
        body += "\n\n圈子里有人聊过类似问题："
        for r in related:
            body += f"\n· 《{r['topic']}》{r['excerpt']}…（#/topic/{r['topic_id']}）"
    return {"answer": body, "related": related, "snippets": top}
