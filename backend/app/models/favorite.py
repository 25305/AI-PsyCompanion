"""收藏表模型。"""

from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin


class Favorite(IdMixin, TimestampMixin, Base):
    """用户收藏：资源、消息或知识点。"""

    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint("user_id", "target_type", "target_id", name="uq_favorite_target"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True, comment="所属用户 ID"
    )
    target_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="收藏对象类型：resource 资源 / message 消息 / knowledge 知识点",
    )
    target_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="收藏对象 ID")
    title: Mapped[str] = mapped_column(String(128), nullable=False, comment="标题快照")
    content: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, default=None, comment="内容快照"
    )
    remark: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default=None, comment="收藏备注"
    )
