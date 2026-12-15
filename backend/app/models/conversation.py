"""会话表模型。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class Conversation(IdMixin, TimestampMixin, Base):
    """一次对话会话，type 区分普通陪伴与咨询师咨询。"""

    __tablename__ = "conversations"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True, comment="所属用户 ID"
    )
    counselor_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("counselors.id"),
        nullable=True,
        default=None,
        comment="关联咨询师 ID，普通对话为空",
    )
    title: Mapped[str] = mapped_column(
        String(128), nullable=False, default="新的对话", comment="会话标题"
    )
    type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="normal",
        comment="会话类型：normal 普通陪伴 / counseling 咨询",
    )
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, comment="状态：1 进行中 / 0 已结束"
    )
    summary: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, default=None, comment="会话摘要"
    )
    message_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="消息条数"
    )
    last_message_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, default=None, comment="最后一条消息时间"
    )
