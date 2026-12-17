"""FastAPI 通用依赖:当前用户、管理员校验、分页参数。"""
from dataclasses import dataclass

import jwt as pyjwt
from fastapi import Depends, Header, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from .errors import forbidden, logged_out, token_invalid
from .security import decode_token, is_blacklisted


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """从 Authorization: Bearer <token> 解析当前登录用户。"""
    if not authorization or not authorization.startswith("Bearer "):
        raise token_invalid("缺少登录凭证")
    token = authorization[len("Bearer "):].strip()
    try:
        payload = decode_token(token)
    except pyjwt.ExpiredSignatureError:
        raise token_invalid("登录已过期,请重新登录")
    except pyjwt.InvalidTokenError:
        raise token_invalid("登录凭证无效")
    if is_blacklisted(payload.get("jti", "")):
        raise logged_out()
    user = db.get(User, int(payload["sub"]))
    if user is None or user.status != 1:
        raise token_invalid("账号不存在或已被禁用")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    """管理端接口:必须为 admin 角色,禁止仅靠前端隐藏入口。"""
    if user.role != "admin":
        raise forbidden("需要管理员权限")
    return user


@dataclass
class PageQuery:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def page_params(
    page: int = Query(default=1, ge=1, description="页码,从 1 开始"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量,最大 100"),
) -> PageQuery:
    return PageQuery(page=page, page_size=page_size)
