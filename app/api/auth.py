"""用户与鉴权接口(任务 3-03):注册、登录、退出。

- 密码 bcrypt 加盐哈希存储,登录签发 JWT
- 校验用户名唯一性与密码强度
"""
import re

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from ..core.deps import get_current_user
from ..core.errors import auth_failed, bad_request, conflict
from ..core.security import (
    blacklist_token,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)
from ..database import get_db
from ..models import User
from ..schemas.common import dt_str, ok

router = APIRouter(prefix="/auth", tags=["鉴权"])

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=20, description="用户名,3-20 位字母/数字/下划线")
    password: str = Field(min_length=8, max_length=64, description="密码,至少 8 位")
    nickname: str = Field(default="", max_length=50)


class LoginIn(BaseModel):
    username: str
    password: str


def check_password_strength(password: str) -> None:
    """密码强度:至少 8 位,且同时包含字母和数字。"""
    if len(password) < 8:
        raise bad_request("密码长度至少 8 位")
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise bad_request("密码必须同时包含字母和数字")


def user_out(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "nickname": u.nickname,
        "avatar": u.avatar,
        "role": u.role,
        "created_at": dt_str(u.created_at),
    }


@router.post("/register", summary="注册")
def register(body: RegisterIn, db: DbSession = Depends(get_db)):
    if not USERNAME_RE.match(body.username):
        raise bad_request("用户名只能包含 3-20 位字母、数字或下划线")
    check_password_strength(body.password)
    exists = db.scalar(select(User).where(User.username == body.username))
    if exists is not None:
        raise conflict("用户名已存在")
    user = User(
        username=body.username,
        password_hash=hash_password(body.password),
        nickname=body.nickname or body.username,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return ok(user_out(user), "注册成功")


@router.post("/login", summary="登录")
def login(body: LoginIn, db: DbSession = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == body.username))
    if user is None or not verify_password(body.password, user.password_hash):
        raise auth_failed()
    if user.status != 1:
        raise auth_failed("账号已被禁用")
    token = create_token(user.id, user.username, user.role)
    return ok({"token": token, "user": user_out(user)}, "登录成功")


@router.post("/logout", summary="退出登录")
def logout(user: User = Depends(get_current_user), authorization: str | None = Header(default=None)):
    """将当前 token 加入黑名单,退出后不可再用。"""
    try:
        if authorization and authorization.startswith("Bearer "):
            payload = decode_token(authorization.split(" ", 1)[1])
            blacklist_token(payload.get("jti", ""))
    except Exception:
        pass
    return ok(message="已退出登录")
