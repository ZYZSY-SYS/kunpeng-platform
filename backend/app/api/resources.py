"""学习资源：按能力项挂载的外部链接（语法速查 / 文档 / 仓库 / 课程 / 博客）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import Competency, Resource
from ..services.competency import competency_index
from .deps import current_user, get_db, optional_user

router = APIRouter(prefix="/api/resources", tags=["学习资源"])

KIND_LABEL = {"syntax": "语法速查", "doc": "官方文档", "repo": "开源仓库",
              "course": "体系课程", "blog": "社区实践"}


def _item(r: Resource, comps: dict) -> dict:
    c = comps.get(r.competency_id)
    return {"id": r.id, "title": r.title, "url": r.url, "kind": r.kind,
            "kind_label": KIND_LABEL.get(r.kind, r.kind), "provider": r.provider,
            "level": r.level, "note": r.note,
            "competency": {"code": c.code, "title": c.title} if c else None}


@router.get("")
def list_resources(kind: str = "", provider: str = "",
                   competency: str = Query(default="", max_length=20),
                   q: str = Query(default="", max_length=60),
                   db: Session = Depends(get_db), user=Depends(optional_user)):
    comps = competency_index(db)
    stmt = select(Resource)
    if kind:
        stmt = stmt.where(Resource.kind == kind)
    if provider:
        stmt = stmt.where(Resource.provider == provider)
    if competency:
        target = next((c for c in comps.values() if c.code == competency), None)
        if not target:
            return {"items": [], "kinds": [], "providers": [], "total": 0}
        stmt = stmt.where(Resource.competency_id == target.id)
    rows = db.scalars(stmt.order_by(Resource.competency_id, Resource.sort)).all()
    kw = q.strip().lower()
    if kw:
        def hit(r: Resource) -> bool:
            c = comps.get(r.competency_id)
            blob = " ".join([r.title or "", r.note or "", r.provider or "",
                             r.url or "", KIND_LABEL.get(r.kind, r.kind or ""),
                             (c.title if c else ""), (c.code if c else "")]).lower()
            return kw in blob
        rows = [r for r in rows if hit(r)]
    kinds = {}
    providers = {}
    for r in db.scalars(select(Resource)).all():
        kinds[r.kind] = kinds.get(r.kind, 0) + 1
        providers[r.provider] = providers.get(r.provider, 0) + 1
    return {
        "items": [_item(r, comps) for r in rows],
        "kinds": [{"code": k, "label": KIND_LABEL.get(k, k), "count": v}
                  for k, v in sorted(kinds.items(), key=lambda x: -x[1])],
        "providers": [{"name": k, "count": v} for k, v in sorted(providers.items(), key=lambda x: -x[1])],
        "total": len(rows),
    }
