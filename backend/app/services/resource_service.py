"""心理资源（文章 / 音视频 / 测评）业务逻辑。"""

from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Resource
from app.repositories.resource_repository import ResourceRepository
from app.services import build_model, normalize_page

# 支持的资源类型
ALLOWED_RESOURCE_TYPES = ("article", "video", "audio", "course")


class ResourceService:
    """资源服务：用户端只读，管理端可维护。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.resource_repo = ResourceRepository(db)

    def list(
        self,
        page: int = 1,
        page_size: int = 10,
        category: Optional[str] = None,
        keyword: Optional[str] = None,
    ):
        """分页查询资源。"""
        return normalize_page(
            self.resource_repo.list(
                page=page,
                page_size=page_size,
                category=(category or "").strip() or None,
                keyword=(keyword or "").strip() or None,
                status=1,  # 用户端只看上架资源
            )
        )

    def get(self, resource_id: int):
        """查询资源详情，同时累加浏览量。"""
        resource = self.resource_repo.get_by_id(resource_id)
        if resource is None:
            raise NotFoundError("资源不存在")
        try:
            self.resource_repo.increase_view_count(resource)
        except Exception:
            # 浏览量统计失败不影响详情返回
            self.db.rollback()
        return resource

    def admin_list(
        self,
        page: int = 1,
        page_size: int = 10,
        category: Optional[str] = None,
        keyword: Optional[str] = None,
    ):
        """管理端分页查询资源（含下架资源）。"""
        return normalize_page(
            self.resource_repo.list(
                page=page,
                page_size=page_size,
                category=(category or "").strip() or None,
                keyword=(keyword or "").strip() or None,
            )
        )

    def admin_create(self, data: dict):
        """管理端新增资源。"""
        payload = dict(data or {})
        title = (payload.get("title") or "").strip()
        if not title:
            raise BadRequestError("资源标题不能为空")
        payload["title"] = title
        if not (payload.get("category") or "").strip():
            raise BadRequestError("资源分类不能为空")
        res_type = (payload.get("type") or "article").strip()
        if res_type not in ALLOWED_RESOURCE_TYPES:
            raise BadRequestError("资源类型不合法，仅支持 article / video / audio / course")
        payload["type"] = res_type

        # TODO: 补充文件类型、大小校验与封面上传逻辑
        return self.resource_repo.create(build_model(Resource, payload))

    def admin_update(self, resource_id: int, data: dict):
        """管理端更新资源。"""
        resource = self.resource_repo.get_by_id(resource_id)
        if resource is None:
            raise NotFoundError("资源不存在")
        payload = dict(data or {})
        if not payload:
            raise BadRequestError("没有可更新的字段")
        return self.resource_repo.update(resource, payload)

    def admin_delete(self, resource_id: int) -> None:
        """管理端删除资源。"""
        resource = self.resource_repo.get_by_id(resource_id)
        if resource is None:
            raise NotFoundError("资源不存在")
        self.resource_repo.delete(resource)
