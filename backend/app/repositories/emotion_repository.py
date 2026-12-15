"""情绪记录数据访问层。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.emotion_record import EmotionRecord


class EmotionRepository:
    """情绪记录表仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    def get_by_id(self, obj_id: int) -> Optional[EmotionRecord]:
        """按主键查询情绪记录。"""
        return self.db.get(EmotionRecord, obj_id)

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[EmotionRecord], int]:
        """分页查询情绪记录，支持 emotion/source 过滤。"""
        stmt = select(EmotionRecord)
        if user_id is not None:
            stmt = stmt.where(EmotionRecord.user_id == user_id)
        emotion = filters.get("emotion")
        if emotion:
            stmt = stmt.where(EmotionRecord.emotion == emotion)
        source = filters.get("source")
        if source:
            stmt = stmt.where(EmotionRecord.source == source)

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(EmotionRecord.recorded_at.desc(), EmotionRecord.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return list(rows), total

    def list_by_user(
        self, user_id: int, page: int = 1, page_size: int = 10
    ) -> tuple[list[EmotionRecord], int]:
        """分页查询某用户的情绪记录（按发生时间倒序）。"""
        return self.list(page=page, page_size=page_size, user_id=user_id)

    def list_between(
        self, user_id: int, start: datetime, end: datetime
    ) -> list[EmotionRecord]:
        """查询某用户在指定时间区间内的全部情绪记录。"""
        stmt = (
            select(EmotionRecord)
            .where(EmotionRecord.user_id == user_id)
            .where(EmotionRecord.recorded_at >= start)
            .where(EmotionRecord.recorded_at <= end)
            .order_by(EmotionRecord.recorded_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def category_stats(self, user_id: int) -> list[tuple[str, int]]:
        """统计某用户各情绪出现次数，按次数倒序。"""
        stmt = (
            select(EmotionRecord.emotion, func.count(EmotionRecord.id))
            .where(EmotionRecord.user_id == user_id)
            .group_by(EmotionRecord.emotion)
            .order_by(func.count(EmotionRecord.id).desc())
        )
        rows = self.db.execute(stmt).all()
        return [(str(emotion), int(count)) for emotion, count in rows]

    def create(self, obj: EmotionRecord) -> EmotionRecord:
        """新增情绪记录。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: EmotionRecord, data: dict) -> EmotionRecord:
        """按字典更新情绪记录字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: EmotionRecord) -> None:
        """删除情绪记录。"""
        self.db.delete(obj)
        self.db.commit()
