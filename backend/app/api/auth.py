"""认证：登录、注册、当前用户。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.security import create_token, hash_password, verify_password
from ..models.models import Competency, User
from ..services.competency import score_map
from .deps import current_user, get_db

router = APIRouter(prefix="/api/auth", tags=["认证"])


class LoginIn(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=6, max_length=64)


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=6, max_length=64)
    real_name: str = Field(min_length=1, max_length=50)
    school: str = Field(default="", max_length=100)
    major: str = Field(default="", max_length=50)


def public(user: User, db: Session) -> dict:
    scores = score_map(db, user.id)
    total = db.scalar(select(func.count(Competency.id))) or 1
    return {"id": user.id, "username": user.username, "name": user.real_name,
            "role": user.role_code, "school": user.school, "major": user.major,
            "grade": user.grade, "points": user.points,
            "level": user.level or "", "primary_discipline": user.primary_discipline,
            "secondary": (user.secondary or "").split(",") if user.secondary else [],
            "goal": user.goal or "", "onboard_done": user.onboard_done or 0,
    "weekly_hours": user.weekly_hours or 6,
            "streak": user.streak or 0,
            "competencies": len([s for s in scores.values() if s >= 40]),
            "avg_score": round(sum(scores.values()) / total) if scores else 0}


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == body.username))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已停用")
    return {"access_token": create_token(user.id, user.role_code), "token_type": "bearer",
            "user": public(user, db)}


@router.post("/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.username == body.username)):
        raise HTTPException(status.HTTP_409_CONFLICT, "用户名已存在")
    user = User(username=body.username, password_hash=hash_password(body.password),
                real_name=body.real_name, role_code="student", school=body.school,
                major=body.major, points=50)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_token(user.id, user.role_code), "token_type": "bearer",
            "user": public(user, db)}


@router.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return public(user, db)
