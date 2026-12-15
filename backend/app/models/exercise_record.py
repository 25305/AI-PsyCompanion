"""心理练习打卡记录表模型。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class ExerciseRecord(IdMixin, TimestampMixin, Base):
    """CBT 呼吸练习等放松训练的打卡记录。"""

    __tablename__ = "exercise_records"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True, comment="所属用户 ID"
    )
    exercise_type: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="练习类型，如 breathing"
    )
    duration_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="练习时长（秒）"
    )
    completed: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, comment="是否完成：1 是 / 0 否"
    )
    feeling_before: Mapped[Optional[int]] = mapped_column(
        SmallInteger, nullable=True, default=None, comment="练习前感受评分 1-5"
    )
    feeling_after: Mapped[Optional[int]] = mapped_column(
        SmallInteger, nullable=True, default=None, comment="练习后感受评分 1-5"
    )
    remark: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="备注"
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, default=None, comment="开始时间"
    )
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, default=None, comment="结束时间"
    )
