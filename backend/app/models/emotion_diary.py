"""情绪日记表模型。"""

from datetime import date
from typing import Optional

from sqlalchemy import Date, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class EmotionDiary(IdMixin, TimestampMixin, Base):
    """用户主动记录的情绪日记。"""

    __tablename__ = "emotion_diaries"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True, comment="所属用户 ID"
    )
    title: Mapped[str] = mapped_column(String(128), nullable=False, comment="日记标题")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="日记正文")
    emotion_primary: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="主要情绪"
    )
    emotion_secondary: Mapped[Optional[str]] = mapped_column(
        String(32), nullable=True, default=None, comment="次要情绪"
    )
    intensity: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.5, comment="情绪强度，0-1"
    )
    stress_source: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, default=None, comment="压力来源"
    )
    support_need: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, default=None, comment="期待的支持方式"
    )
    trigger_event: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="触发事件"
    )
    tags: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="标签，逗号分隔"
    )
    diary_date: Mapped[date] = mapped_column(
        Date, nullable=False, index=True, comment="日记所属日期"
    )
