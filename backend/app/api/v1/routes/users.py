"""用户资料接口（当前登录用户）。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.response import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.user import UserOut, UserProfileUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["用户"])


@router.get("/me", summary="获取个人资料")
def get_profile(
    current_user=Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    """查询当前登录用户的资料。"""
    profile = UserService(db).get_profile(current_user)
    return success(UserOut.model_validate(profile).model_dump(by_alias=True))


@router.put("/me", summary="更新个人资料")
def update_profile(
    payload: UserProfileUpdate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """更新昵称、头像、性别、年龄等资料字段。"""
    profile = UserService(db).update_profile(current_user, payload)
    return success(UserOut.model_validate(profile).model_dump(by_alias=True), message="资料已更新")
