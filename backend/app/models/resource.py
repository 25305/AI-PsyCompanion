"""心理资源表模型。"""

from typing import Optional

from sqlalchemy import Integer, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class Resource(IdMixin, TimestampMixin, Base):
    """心理科普与练习资源。"""

    __tablename__ = "resources"

    title: Mapped[str] = mapped_column(String(128), nullable=False, comment="资源标题")
    category: Mapped[str] = mapped_column(String(32), nullable=False, comment="资源分类")
    type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="article",
        comment="资源类型：article 文章 / video 视频 / audio 音频 / course 课程",
    )
    summary: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="摘要"
    )
    content: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, default=None, comment="正文内容"
    )
    cover_url: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="封面图地址"
    )
    url: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="外部链接"
    )
    duration: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="时长（秒）"
    )
    tags: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="标签，逗号分隔"
    )
    view_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="浏览次数"
    )
    status: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=1, comment="状态：1 上架 / 0 下架"
    )
