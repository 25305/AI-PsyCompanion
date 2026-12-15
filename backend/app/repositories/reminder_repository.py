"""提醒数据访问层。"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.reminder import Reminder


class ReminderRepository:
    """提醒表仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    def get_by_id(self, obj_id: int) -> Optional[Reminder]:
        """按主键查询提醒。"""
        return self.db.get(Reminder, obj_id)

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[Reminder], int]:
        """分页查询提醒，支持 status/remind_type 过滤。"""
        stmt = select(Reminder)
        if user_id is not None:
            stmt = stmt.where(Reminder.user_id == user_id)
        status = filters.get("status")
        if status:
            stmt = stmt.where(Reminder.status == status)
        remind_type = filters.get("remind_type")
        if remind_type:
            stmt = stmt.where(Reminder.remind_type == remind_type)

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(Reminder.remind_at.asc(), Reminder.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return list(rows), total

    def list_by_user(self, user_id: int, status: Optional[str] = None) -> list[Reminder]:
        """查询某用户的全部提醒（可按状态过滤），按提醒时间正序。"""
        stmt = select(Reminder).where(Reminder.user_id == user_id)
        if status:
            stmt = stmt.where(Reminder.status == status)
        stmt = stmt.order_by(Reminder.remind_at.asc(), Reminder.id.asc())
        return list(self.db.scalars(stmt).all())

    def create(self, obj: Reminder) -> Reminder:
        """新增提醒。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: Reminder, data: dict) -> Reminder:
        """按字典更新提醒字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: Reminder) -> None:
        """删除提醒。"""
        self.db.delete(obj)
        self.db.commit()
