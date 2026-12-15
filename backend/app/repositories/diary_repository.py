"""情绪日记数据访问层。"""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.models.emotion_diary import EmotionDiary


class DiaryRepository:
    """情绪日记表仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    def get_by_id(self, obj_id: int) -> Optional[EmotionDiary]:
        """按主键查询日记。"""
        return self.db.get(EmotionDiary, obj_id)

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[EmotionDiary], int]:
        """分页查询日记，支持 emotion/keyword/start_date/end_date 过滤。"""
        stmt = select(EmotionDiary)
        if user_id is not None:
            stmt = stmt.where(EmotionDiary.user_id == user_id)
        emotion = filters.get("emotion")
        if emotion:
            stmt = stmt.where(EmotionDiary.emotion_primary == emotion)
        keyword = filters.get("keyword")
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(
                or_(EmotionDiary.title.like(like), EmotionDiary.content.like(like))
            )
        start_date = filters.get("start_date")
        if start_date is not None:
            stmt = stmt.where(EmotionDiary.diary_date >= start_date)
        end_date = filters.get("end_date")
        if end_date is not None:
            stmt = stmt.where(EmotionDiary.diary_date <= end_date)

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(EmotionDiary.diary_date.desc(), EmotionDiary.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return list(rows), total

    def list_by_user(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 10,
        emotion: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> tuple[list[EmotionDiary], int]:
        """分页查询某用户的日记。"""
        return self.list(
            page=page,
            page_size=page_size,
            user_id=user_id,
            emotion=emotion,
            start_date=start_date,
            end_date=end_date,
        )

    def list_by_date_range(
        self, user_id: int, start_date: date, end_date: date
    ) -> list[EmotionDiary]:
        """查询某用户在日期区间内的全部日记。"""
        stmt = (
            select(EmotionDiary)
            .where(EmotionDiary.user_id == user_id)
            .where(EmotionDiary.diary_date >= start_date)
            .where(EmotionDiary.diary_date <= end_date)
            .order_by(EmotionDiary.diary_date.asc(), EmotionDiary.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def create(self, obj: EmotionDiary) -> EmotionDiary:
        """新增日记。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: EmotionDiary, data: dict) -> EmotionDiary:
        """按字典更新日记字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: EmotionDiary) -> None:
        """删除日记。"""
        self.db.delete(obj)
        self.db.commit()
