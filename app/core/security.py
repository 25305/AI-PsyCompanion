"""安全组件:密码加盐哈希(bcrypt)、JWT 签发与校验、退出令牌黑名单。"""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from ..config import settings

ALGORITHM = "HS256"

# 已退出令牌的 jti 黑名单(进程内存实现;重启后失效,演示环境够用)
TOKEN_BLACKLIST: set[str] = set()


def hash_password(password: str) -> str:
    """bcrypt 加盐哈希,返回可入库的字符串。"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_token(user_id: int, username: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])


def blacklist_token(jti: str) -> None:
    TOKEN_BLACKLIST.add(jti)


def is_blacklisted(jti: str) -> bool:
    return jti in TOKEN_BLACKLIST
