"""公共依赖：会话、鉴权、角色。"""
from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..core.db import SessionLocal
from ..core.security import decode_token
from ..models.models import User

bearer = HTTPBearer(auto_error=False)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db: Session = Depends(get_db)) -> User:
    if cred is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "未登录")
    data = decode_token(cred.credentials)
    if not data:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "登录已过期")
    user = db.get(User, data["uid"])
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "账号不可用")
    return user


def optional_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer),
                  db: Session = Depends(get_db)) -> User | None:
    if cred is None:
        return None
    data = decode_token(cred.credentials)
    return db.get(User, data["uid"]) if data else None


def require_roles(*roles: str):
    def _dep(user: User = Depends(current_user)) -> User:
        if user.role_code not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "没有该操作权限")
        return user
    return _dep
