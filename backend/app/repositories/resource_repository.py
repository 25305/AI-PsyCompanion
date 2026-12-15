"""心理资源数据访问层。"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.models.resource import Resource


class ResourceRepository:
    """资源表仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    def get_by_id(self, obj_id: int) -> Optional[Resource]:
        """按主键查询资源。"""
        return self.db.get(Resource, obj_id)

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[Resource], int]:
        """分页查询资源，支持 category/keyword/type/status 过滤。"""
        stmt = select(Resource)
        category = filters.get("category")
        if category:
            stmt = stmt.where(Resource.category == category)
        res_type = filters.get("type")
        if res_type:
            stmt = stmt.where(Resource.type == res_type)
        status = filters.get("status")
        if status is not None:
            stmt = stmt.where(Resource.status == status)
        keyword = filters.get("keyword")
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(or_(Resource.title.like(like), Resource.summary.like(like)))

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(Resource.id.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return list(rows), total

    def increase_view_count(self, obj: Resource) -> Resource:
        """浏览次数加一。"""
        obj.view_count = int(obj.view_count or 0) + 1
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def create(self, obj: Resource) -> Resource:
        """新增资源。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: Resource, data: dict) -> Resource:
        """按字典更新资源字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: Resource) -> None:
        """删除资源。"""
        self.db.delete(obj)
        self.db.commit()
