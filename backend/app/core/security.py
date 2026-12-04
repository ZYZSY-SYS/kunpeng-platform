"""口令哈希 + 签名 token（无第三方 JWT 依赖）。"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

from .config import settings


def hash_password(raw: str) -> str:
    from passlib.context import CryptContext
    return CryptContext(schemes=["bcrypt"], deprecated="auto").hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    from passlib.context import CryptContext
    try:
        return CryptContext(schemes=["bcrypt"], deprecated="auto").verify(raw, hashed)
    except Exception:
        return False


def _sign(payload: bytes) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), payload, hashlib.sha256).hexdigest()


def create_token(user_id: int, role: str) -> str:
    body = json.dumps({"uid": user_id, "role": role,
                       "exp": int(time.time()) + settings.TOKEN_TTL_MINUTES * 60},
                      separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(body).decode().rstrip("=") + "." + _sign(body)


def decode_token(token: str) -> dict | None:
    try:
        b64, sig = token.split(".")
        body = base64.urlsafe_b64decode(b64 + "=" * (-len(b64) % 4))
        if not hmac.compare_digest(sig, _sign(body)):
            return None
        data = json.loads(body)
        return data if data["exp"] > time.time() else None
    except Exception:
        return None
