"""心理资源、收藏与提醒表。"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, SmallInteger, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from .base import now_cn


class PsychResource(Base):
    __tablename__ = "psych_resources"
    __table_args__ = (Index("idx_resources_category", "category", "status"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # 科普文章/音频/视频/自助练习
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cover: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)  # 1 上架 / 0 下架
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn, onupdate=now_cn)


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint("user_id", "favorite_type", "target_id", name="uk_fav_user_type_target"),
        Index("idx_favorites_user", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    favorite_type: Mapped[str] = mapped_column(String(20), nullable=False)  # message/resource
    target_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)


class Reminder(Base):
    __tablename__ = "reminders"
    __table_args__ = (Index("idx_reminders_user_time", "user_id", "remind_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    remind_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    repeat_type: Mapped[str] = mapped_column(String(20), nullable=False, default="none")  # none/daily/weekly
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)  # 1 待提醒 / 0 已完成或取消
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_cn, onupdate=now_cn)
