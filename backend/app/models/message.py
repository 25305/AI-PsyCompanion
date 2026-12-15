"""消息表模型。"""

from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class Message(IdMixin, TimestampMixin, Base):
    """会话中的一条消息，包含情绪与风险识别结果。"""

    __tablename__ = "messages"

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id"), nullable=False, index=True, comment="所属会话 ID"
    )
    role: Mapped[str] = mapped_column(
        String(20), nullable=False, default="user", comment="角色：user / assistant / system"
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="消息内容")
    emotion: Mapped[Optional[str]] = mapped_column(
        String(32), nullable=True, default=None, comment="识别出的主情绪"
    )
    risk_level: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        default=None,
        comment="风险等级：none / low / medium / high",
    )
    tool_calls_json: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, default=None, comment="工具调用记录（JSON 字符串）"
    )
    tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="消耗 token 数"
    )
