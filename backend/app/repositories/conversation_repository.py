"""会话数据访问层。"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation


class ConversationRepository:
    """会话表仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    def get_by_id(self, obj_id: int) -> Optional[Conversation]:
        """按主键查询会话。"""
        return self.db.get(Conversation, obj_id)

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[Conversation], int]:
        """分页查询会话，支持 type/status/keyword 过滤。"""
        stmt = select(Conversation)
        if user_id is not None:
            stmt = stmt.where(Conversation.user_id == user_id)
        conv_type = filters.get("type")
        if conv_type:
            stmt = stmt.where(Conversation.type == conv_type)
        status = filters.get("status")
        if status is not None:
            stmt = stmt.where(Conversation.status == status)
        keyword = filters.get("keyword")
        if keyword:
            stmt = stmt.where(Conversation.title.like(f"%{keyword}%"))

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(Conversation.last_message_at.desc(), Conversation.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return list(rows), total

    def list_by_user(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 10,
        keyword: Optional[str] = None,
    ) -> tuple[list[Conversation], int]:
        """分页查询某用户的会话，最近有消息的排在前面。"""
        stmt = select(Conversation).where(Conversation.user_id == user_id)
        if keyword:
            stmt = stmt.where(Conversation.title.like(f"%{keyword}%"))
        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(Conversation.last_message_at.desc(), Conversation.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return list(rows), total

    def count_by_user(self, user_id: int) -> int:
        """统计某用户的会话总数。"""
        total = self.db.scalar(
            select(func.count()).select_from(Conversation).where(Conversation.user_id == user_id)
        )
        return int(total or 0)

    def create(self, obj: Conversation) -> Conversation:
        """新增会话。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: Conversation, data: dict) -> Conversation:
        """按字典更新会话字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: Conversation) -> None:
        """删除会话。"""
        self.db.delete(obj)
        self.db.commit()
