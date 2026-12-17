"""个人信息接口(任务 3-03):查询与修改。"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DbSession

from ..core.deps import get_current_user
from ..core.errors import auth_failed, bad_request
from ..core.security import hash_password, verify_password
from ..database import get_db
from ..models import User
from ..schemas.common import dt_str, ok
from .auth import user_out

router = APIRouter(prefix="/users", tags=["用户"])


class ProfileUpdate(BaseModel):
    nickname: str | None = Field(default=None, max_length=50)
    avatar: str | None = Field(default=None, max_length=255)


class PasswordUpdate(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=64)


@router.get("/me", summary="查询个人信息")
def get_me(user: User = Depends(get_current_user)):
    return ok(user_out(user))


@router.put("/me", summary="修改个人信息")
def update_me(
    body: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    if body.nickname is not None:
        if not body.nickname.strip():
            raise bad_request("昵称不能为空")
        user.nickname = body.nickname.strip()
    if body.avatar is not None:
        user.avatar = body.avatar
    db.commit()
    db.refresh(user)
    return ok(user_out(user), "修改成功")


@router.put("/me/password", summary="修改密码")
def change_password(
    body: PasswordUpdate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    if not verify_password(body.old_password, user.password_hash):
        raise auth_failed("原密码错误")
    if body.old_password == body.new_password:
        raise bad_request("新密码不能与原密码相同")
    if not any(c.isalpha() for c in body.new_password) or not any(c.isdigit() for c in body.new_password):
        raise bad_request("密码必须同时包含字母和数字")
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return ok(message="密码修改成功,请重新登录")


@router.get("/profile", summary="个人信息详情(含角色)")
def get_profile(user: User = Depends(get_current_user)):
    return ok({**user_out(user), "created_at": dt_str(user.created_at)})
