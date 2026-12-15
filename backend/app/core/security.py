"""密码哈希、JWT 签发与校验，以及鉴权依赖。"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthError, PermissionDeniedError
from app.db.session import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)


# ---------- 密码 ----------
def hash_password(raw_password: str) -> str:
    """生成密码哈希。"""
    return pwd_context.hash(raw_password)


def verify_password(raw_password: str, password_hash: str) -> bool:
    """校验明文密码与哈希是否匹配。"""
    try:
        return pwd_context.verify(raw_password, password_hash)
    except ValueError:
        return False


# ---------- JWT ----------
def create_access_token(
    subject: int | str,
    role: str = "student",
    expires_minutes: Optional[int] = None,
) -> str:
    """签发访问令牌。"""
    expire = datetime.now(tz=timezone.utc) + timedelta(
        minutes=expires_minutes or settings.JWT_EXPIRE_MINUTES
    )
    payload = {"sub": str(subject), "role": role, "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """解析访问令牌，失败抛出鉴权异常。"""
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as exc:
        raise AuthError("登录状态已失效，请重新登录") from exc


# ---------- 鉴权依赖 ----------
def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """从 Authorization: Bearer <token> 解析当前登录用户。"""
    from app.models.user import User  # 延迟导入，避免循环依赖

    if credentials is None or not credentials.credentials:
        raise AuthError()
    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise AuthError()

    user = db.get(User, int(user_id))
    if user is None:
        raise AuthError("用户不存在")
    if getattr(user, "status", 1) != 1:
        raise PermissionDeniedError("账号已被禁用")
    return user


def require_roles(*roles: str):
    """生成校验指定角色的依赖。"""

    def _checker(current_user=Depends(get_current_user)):
        if roles and getattr(current_user, "role", None) not in roles:
            raise PermissionDeniedError()
        return current_user

    return _checker


def require_admin(current_user=Depends(get_current_user)):
    """要求管理员角色（管理端接口必须挂该依赖）。"""
    if getattr(current_user, "role", None) != "admin":
        raise PermissionDeniedError("仅管理员可访问")
    return current_user


def require_student(current_user=Depends(get_current_user)):
    """要求学生角色。"""
    if getattr(current_user, "role", None) not in ("student", "admin"):
        raise PermissionDeniedError()
    return current_user
