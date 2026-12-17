"""情绪日记、情绪记录与练习记录表。"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from .base import now_cn

# 情绪类别:开心/平静/难过/焦虑/生气/疲惫
MOOD_TYPES = ("happy", "calm", "sad", "anxious", "angry", "tired")


class MoodDiary(Base):
    __tablename__ = "mood_diaries"
    __table_args__ = (
        Index("idx_diaries_user_time", "user_id", "created_at"),
        Index("idx_diaries_user_mood", "user_id", "mood_type"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    mood_type: Mapped[str] = mapped_column(String(20), nullable=False)
    mood_intensity: Mapped[int] = mapped_column(SmallInteger, nullable=False)  # 1-10
    weather: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn, onupdate=now_cn)


class MoodRecord(Base):
    __tablename__ = "mood_records"
    __table_args__ = (Index("idx_mood_records_user_time", "user_id", "recorded_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    mood_type: Mapped[str] = mapped_column(String(20), nullable=False)
    mood_intensity: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    note: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)


class ExerciseRecord(Base):
    __tablename__ = "exercise_records"
    __table_args__ = (Index("idx_exercise_records_user", "user_id", "done_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    resource_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("psych_resources.id", ondelete="SET NULL"), nullable=True
    )
    exercise_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 呼吸练习/正念冥想/肌肉放松/情绪日记
    duration_minutes: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    done_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)
    note: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)
