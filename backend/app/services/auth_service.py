"""认证相关业务逻辑：注册、登录、退出。"""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    AuthError,
    BadRequestError,
    ConflictError,
    PermissionDeniedError,
)
from app.core.logging import get_logger
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.repositories.user_repository import UserRepository
from app.services import build_model

logger = get_logger("app.services.auth")

# 自助注册仅允许这两类角色，管理员账号由 seed 脚本创建
ALLOWED_REGISTER_ROLES = ("student", "counselor")


class AuthService:
    """注册登录服务。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)

    def register(self, payload) -> User:
        """注册新用户，返回用户对象。"""
        username = (getattr(payload, "username", "") or "").strip()
        password = getattr(payload, "password", "") or ""
        role = (getattr(payload, "role", None) or "student").strip()

        if not username or not password:
            raise BadRequestError("用户名与密码不能为空")
        if len(password) < 6:
            raise BadRequestError("密码长度至少 6 位")
        if role not in ALLOWED_REGISTER_ROLES:
            raise BadRequestError("注册角色不合法，仅支持 student / counselor")

        if self.user_repo.get_by_username(username) is not None:
            raise ConflictError("用户名已被注册")

        data = {
            "username": username,
            "password_hash": hash_password(password),
            "nickname": getattr(payload, "nickname", None) or username,
            "email": getattr(payload, "email", None),
            "phone": getattr(payload, "phone", None),
            "role": role,
            "status": 1,
        }
        # TODO: 咨询师注册可增加资质审核流程（先落审核表，审核通过后再置 status=1）
        user = self.user_repo.create(build_model(User, data))
        logger.info("新用户注册成功: id=%s role=%s", getattr(user, "id", None), role)
        return user

    def login(self, payload) -> dict:
        """登录，返回令牌与用户信息。"""
        username = (getattr(payload, "username", "") or "").strip()
        password = getattr(payload, "password", "") or ""
        if not username or not password:
            raise BadRequestError("用户名与密码不能为空")

        user = self.user_repo.get_by_username(username)
        if user is None or not verify_password(password, getattr(user, "password_hash", "")):
            raise AuthError("用户名或密码错误")
        if getattr(user, "status", 1) != 1:
            raise PermissionDeniedError("账号已被禁用，请联系管理员")

        token = create_access_token(getattr(user, "id"), role=getattr(user, "role", "student"))
        user = self.user_repo.update(user, {"last_login_at": datetime.now()})

        return {
            "token": token,
            "tokenType": "Bearer",
            "expiresIn": settings.JWT_EXPIRE_MINUTES * 60,
            "user": user,
        }

    def logout(self, user) -> Optional[None]:
        """退出登录。

        JWT 无状态，服务端只需记录日志；
        TODO: 若需要强制失效，可引入 Redis 黑名单存储 token 指纹。
        """
        logger.info("用户退出登录: id=%s", getattr(user, "id", None))
        return None
