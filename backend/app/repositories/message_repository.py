"""消息数据访问层。"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message


class MessageRepository:
    """消息表仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    def get_by_id(self, obj_id: int) -> Optional[Message]:
        """按主键查询消息。"""
        return self.db.get(Message, obj_id)

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[Message], int]:
        """分页查询消息，支持 conversation_id/role/keyword 过滤。"""
        stmt = select(Message)
        conversation_id = filters.get("conversation_id")
        if conversation_id is not None:
            stmt = stmt.where(Message.conversation_id == conversation_id)
        role = filters.get("role")
        if role:
            stmt = stmt.where(Message.role == role)
        keyword = filters.get("keyword")
        if keyword:
            stmt = stmt.where(Message.content.like(f"%{keyword}%"))
        if user_id is not None:
            # 消息不直接归属用户，借助会话表过滤
            stmt = stmt.join(Conversation, Message.conversation_id == Conversation.id).where(
                Conversation.user_id == user_id
            )

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(Message.id.asc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return list(rows), total

    def list_by_conversation(
        self, conversation_id: int, page: int = 1, page_size: int = 10
    ) -> tuple[list[Message], int]:
        """按会话分页查询消息（按时间正序）。"""
        stmt = select(Message).where(Message.conversation_id == conversation_id)
        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(Message.id.asc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return list(rows), total

    def count_by_conversation(self, conversation_id: int) -> int:
        """统计某会话的消息条数。"""
        total = self.db.scalar(
            select(func.count()).select_from(Message).where(Message.conversation_id == conversation_id)
        )
        return int(total or 0)

    def get_last_by_conversation(self, conversation_id: int) -> Optional[Message]:
        """查询某会话最后一条消息。"""
        return self.db.scalar(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id.desc())
            .limit(1)
        )

    def create(self, obj: Message) -> Message:
        """新增消息。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: Message, data: dict) -> Message:
        """按字典更新消息字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: Message) -> None:
        """删除消息。"""
        self.db.delete(obj)
        self.db.commit()
