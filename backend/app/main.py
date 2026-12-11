"""应用入口：路由 + 静态页面 + 健康检查。"""
from __future__ import annotations

import pathlib

from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .api import (
    admin, agent, ai, ai_teacher, auth, battle, career, certificates, chain,
    community, competencies, courses, goals, hardware, hire, interview, interview_invites, jobs, messages,
    milestones, path, profile, projects, quiz, resources, sandbox, tasks,
    uploads, voice, workbench,
)
from .core.config import settings

app = FastAPI(title=settings.APP_NAME, version="2.0.0",
              description="项目二 v2 · 鲲鹏创新人才培养平台（能力驱动）")

app.add_middleware(GZipMiddleware, minimum_size=800)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"], allow_credentials=False)

STATIC = pathlib.Path(__file__).resolve().parents[1] / "static"
(STATIC / "uploads").mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=STATIC / "uploads"), name="uploads")


@app.middleware("http")
async def no_cache(request, call_next):
    resp = await call_next(request)
    path = request.url.path
    if path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    elif path.startswith("/assets/") or path in ("/", "/admin"):
        # 前端脚本改动后避免浏览器用旧缓存（演示现场常见问题）
        resp.headers["Cache-Control"] = "no-cache"
    return resp


for r in (auth, courses, competencies, milestones, workbench, path, jobs,
          resources, profile, quiz, certificates, tasks, community, goals,
          battle, projects, admin, uploads, voice, agent, ai, interview, sandbox,
          messages, ai_teacher, career, hire, chain, hardware, interview_invites):
    app.include_router(r.router)


@app.get("/api/health", tags=["系统"])
def health():
    ok = True
    try:
        from .core.db import SessionLocal
        s = SessionLocal()
        try:
            s.execute(text("SELECT 1"))
        finally:
            s.close()
    except Exception:
        ok = False
    return {"status": "ok" if ok else "degraded", "app": settings.APP_NAME, "db": ok}


@app.get("/", include_in_schema=False)
def portal():
    return FileResponse(STATIC / "app.html",
                        headers={"Cache-Control": "no-store, must-revalidate"})


@app.get("/admin", include_in_schema=False)
def admin_page():
    return FileResponse(STATIC / "admin.html",
                        headers={"Cache-Control": "no-store, must-revalidate"})


app.mount("/assets", StaticFiles(directory=str(STATIC / "assets")), name="assets")


@app.get("/favicon.svg", include_in_schema=False)
def favicon():
    return FileResponse(STATIC / "assets" / "favicon.svg", media_type="image/svg+xml")
