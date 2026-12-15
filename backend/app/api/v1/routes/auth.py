"""认证接口：注册、登录、登出、当前用户与修改密码。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.response import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.auth import ChangePasswordRequest, LoginRequest, RegisterRequest
from app.schemas.user import UserOut
from app.services.auth_service import AuthService
from app.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", summary="学生注册")
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    """注册新账号（Service 内部默认学生角色），返回用户信息。"""
    user = AuthService(db).register(payload)
    return success(UserOut.model_validate(user).model_dump(by_alias=True), message="注册成功")


@router.post("/login", summary="登录")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> dict:
    """校验账号密码并签发访问令牌。"""
    token_data = AuthService(db).login(payload)
    # 把 ORM 用户对象转换为可序列化的响应模型
    token_data["user"] = UserOut.model_validate(token_data["user"]).model_dump(by_alias=True)
    return success(token_data, message="登录成功")


@router.post("/logout", summary="登出")
def logout(
    current_user=Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    """清空服务端登录状态（JWT 场景仅做记录）。"""
    AuthService(db).logout(current_user)
    return success(message="已退出登录")


@router.get("/me", summary="当前登录用户")
def me(current_user=Depends(get_current_user)) -> dict:
    """返回当前登录用户的基础信息。"""
    return success(UserOut.model_validate(current_user).model_dump(by_alias=True))


@router.put("/password", summary="修改密码")
def change_password(
    payload: ChangePasswordRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """校验原密码后更新为新密码。"""
    UserService(db).change_password(current_user, payload.old_password, payload.new_password)
    return success(message="密码修改成功")
