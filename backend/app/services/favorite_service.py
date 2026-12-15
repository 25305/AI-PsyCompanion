"""收藏业务逻辑。"""

from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError, PermissionDeniedError
from app.models import Favorite
from app.repositories.favorite_repository import FavoriteRepository
from app.services import build_model, normalize_page

# 支持的收藏对象类型
ALLOWED_TARGET_TYPES = ("resource", "message", "knowledge")


class FavoriteService:
    """收藏服务：支持资源、消息、知识点等多种目标类型。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.favorite_repo = FavoriteRepository(db)

    def create(self, user, payload):
        """新增收藏，重复收藏同一目标抛冲突异常。"""
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        target_type = (data.get("target_type") or "").strip()
        target_id = data.get("target_id")
        if not target_type or target_id is None:
            raise BadRequestError("收藏目标类型与目标 ID 不能为空")
        if target_type not in ALLOWED_TARGET_TYPES:
            raise BadRequestError("收藏目标类型不合法，仅支持 resource / message / knowledge")
        if not (data.get("title") or "").strip():
            raise BadRequestError("收藏标题不能为空")

        exists = self.favorite_repo.get_by_target(
            getattr(user, "id"), target_type, int(target_id)
        )
        if exists is not None:
            raise ConflictError("已经收藏过该内容")

        data["user_id"] = getattr(user, "id", None)
        data["target_id"] = int(target_id)
        return self.favorite_repo.create(build_model(Favorite, data))

    def list(
        self,
        user,
        page: int = 1,
        page_size: int = 10,
        target_type: Optional[str] = None,
    ):
        """当前用户的收藏分页列表。"""
        return normalize_page(
            self.favorite_repo.list_by_user(
                getattr(user, "id"),
                page,
                page_size,
                target_type=(target_type or "").strip() or None,
            )
        )

    def delete(self, user, favorite_id: int) -> None:
        """取消收藏。"""
        favorite = self.favorite_repo.get_by_id(favorite_id)
        if favorite is None:
            raise NotFoundError("收藏记录不存在")
        if getattr(favorite, "user_id", None) != getattr(user, "id", None):
            raise PermissionDeniedError("无权操作该收藏")
        self.favorite_repo.delete(favorite)
