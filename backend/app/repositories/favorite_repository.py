"""收藏数据访问层。"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.favorite import Favorite


class FavoriteRepository:
    """收藏表仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    def get_by_id(self, obj_id: int) -> Optional[Favorite]:
        """按主键查询收藏。"""
        return self.db.get(Favorite, obj_id)

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[Favorite], int]:
        """分页查询收藏，支持 target_type 过滤。"""
        stmt = select(Favorite)
        if user_id is not None:
            stmt = stmt.where(Favorite.user_id == user_id)
        target_type = filters.get("target_type")
        if target_type:
            stmt = stmt.where(Favorite.target_type == target_type)

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(Favorite.id.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return list(rows), total

    def list_by_user(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 10,
        target_type: Optional[str] = None,
    ) -> tuple[list[Favorite], int]:
        """分页查询某用户的收藏。"""
        return self.list(
            page=page, page_size=page_size, user_id=user_id, target_type=target_type
        )

    def get_by_target(
        self, user_id: int, target_type: str, target_id: int
    ) -> Optional[Favorite]:
        """按用户与收藏对象查询是否已收藏。"""
        return self.db.scalar(
            select(Favorite)
            .where(Favorite.user_id == user_id)
            .where(Favorite.target_type == target_type)
            .where(Favorite.target_id == target_id)
        )

    def create(self, obj: Favorite) -> Favorite:
        """新增收藏。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: Favorite, data: dict) -> Favorite:
        """按字典更新收藏字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: Favorite) -> None:
        """删除收藏。"""
        self.db.delete(obj)
        self.db.commit()
