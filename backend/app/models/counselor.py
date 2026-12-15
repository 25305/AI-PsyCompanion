"""咨询师档案表模型。"""

from typing import Optional

from sqlalchemy import ForeignKey, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class Counselor(IdMixin, TimestampMixin, Base):
    """咨询师档案，与 users 表一对一。"""

    __tablename__ = "counselors"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        unique=True,
        comment="关联用户 ID",
    )
    real_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="真实姓名")
    title: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, default=None, comment="职称，如 国家二级心理咨询师"
    )
    specialty: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="擅长领域"
    )
    introduction: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, default=None, comment="个人简介"
    )
    avatar: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="头像地址"
    )
    available_time: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="可预约时间描述"
    )
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, comment="状态：1 可预约 / 0 停用"
    )
