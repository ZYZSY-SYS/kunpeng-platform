"""数据库：SQLite 相对路径固定到项目根，可切 MySQL。"""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .config import ROOT, settings


def _abs(url: str) -> str:
    prefix = "sqlite:///./"
    if url.startswith(prefix):
        p = (ROOT / url[len(prefix):]).resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{p.as_posix()}"
    return url


DATABASE_URL = _abs(settings.DATABASE_URL)
engine = create_engine(
    DATABASE_URL, pool_pre_ping=True, future=True,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
