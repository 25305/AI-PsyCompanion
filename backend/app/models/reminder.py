"""提醒表模型。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class Reminder(IdMixin, TimestampMixin, Base):
    """日记、练习或自定义提醒。"""

    __tablename__ = "reminders"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True, comment="所属用户 ID"
    )
    title: Mapped[str] = mapped_column(String(128), nullable=False, comment="提醒标题")
    content: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="提醒内容"
    )
    remind_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="exercise",
        comment="提醒类型：diary 日记 / exercise 练习 / custom 自定义",
    )
    remind_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, index=True, comment="提醒时间"
    )
    repeat_rule: Mapped[str] = mapped_column(
        String(32), nullable=False, default="none", comment="重复规则：none/daily/weekly"
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        comment="状态：pending 待提醒 / done 已完成 / cancelled 已取消",
    )
