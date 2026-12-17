"""会话与消息表。"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, JSON, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from .base import now_cn


class Session(Base):
    __tablename__ = "sessions"
    __table_args__ = (Index("idx_sessions_user_time", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False, default="新的对话")
    session_type: Mapped[str] = mapped_column(String(20), nullable=False, default="chat")  # chat/counseling
    counselor_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("counselors.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)  # 1 进行中 / 0 已结束
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn, onupdate=now_cn)


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (Index("idx_messages_session_time", "session_id", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user/assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[str] = mapped_column(String(20), nullable=False, default="text")
    referenced_chunks: Mapped[str | None] = mapped_column(JSON, nullable=True)  # 引用的知识片段
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)
