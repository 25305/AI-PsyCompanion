"""情绪记录表模型。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class EmotionRecord(IdMixin, TimestampMixin, Base):
    """细粒度情绪记录，来源可为对话、日记或手动录入。"""

    __tablename__ = "emotion_records"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True, comment="所属用户 ID"
    )
    diary_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("emotion_diaries.id"), nullable=True, default=None, comment="关联日记 ID"
    )
    conversation_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("conversations.id"), nullable=True, default=None, comment="关联会话 ID"
    )
    message_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("messages.id"), nullable=True, default=None, comment="关联消息 ID"
    )
    emotion: Mapped[str] = mapped_column(String(32), nullable=False, comment="情绪名称")
    intensity: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.5, comment="情绪强度，0-1"
    )
    stress_source: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, default=None, comment="压力来源"
    )
    support_need: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, default=None, comment="期待的支持方式"
    )
    source: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="chat",
        comment="来源：chat 对话 / diary 日记 / manual 手动",
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, index=True, comment="情绪发生时间"
    )
