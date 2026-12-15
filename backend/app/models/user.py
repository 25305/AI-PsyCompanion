"""用户表模型。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class User(IdMixin, TimestampMixin, Base):
    """系统用户：学生、咨询师、管理员共用一张表，用 role 区分。"""

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, comment="登录账号"
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False, comment="密码哈希")
    nickname: Mapped[str] = mapped_column(
        String(64), nullable=False, default="", comment="昵称"
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True, default=None, comment="邮箱"
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(32), nullable=True, default=None, comment="手机号"
    )
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="student",
        comment="角色：admin 管理员 / counselor 咨询师 / student 学生",
    )
    avatar: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="头像地址"
    )
    gender: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=0, comment="性别：0 未知 / 1 男 / 2 女"
    )
    age: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, default=None, comment="年龄"
    )
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, comment="状态：1 正常 / 0 禁用"
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, default=None, comment="最近登录时间"
    )
