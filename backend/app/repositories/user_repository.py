"""用户与咨询师档案的数据访问层。"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.models.counselor import Counselor
from app.models.user import User


class UserRepository:
    """用户表与咨询师档案表的仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    # ---------- 内部工具 ----------
    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    # ---------- 用户 ----------
    def get_by_id(self, obj_id: int) -> Optional[User]:
        """按主键查询用户。"""
        return self.db.get(User, obj_id)

    def get_by_username(self, username: str) -> Optional[User]:
        """按登录账号查询用户。"""
        return self.db.scalar(select(User).where(User.username == username))

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[User], int]:
        """分页查询用户，支持 role/status/keyword 过滤。"""
        stmt = select(User)
        if user_id is not None:
            stmt = stmt.where(User.id == user_id)
        role = filters.get("role")
        if role:
            stmt = stmt.where(User.role == role)
        status = filters.get("status")
        if status is not None:
            stmt = stmt.where(User.status == status)
        keyword = filters.get("keyword")
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(or_(User.username.like(like), User.nickname.like(like)))

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(User.id.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return list(rows), total

    def list_by_role(self, role: str, page: int = 1, page_size: int = 10) -> tuple[list[User], int]:
        """按角色分页查询用户。"""
        return self.list(page=page, page_size=page_size, role=role)

    def create(self, obj: User) -> User:
        """新增用户。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: User, data: dict) -> User:
        """按字典更新用户字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: User) -> None:
        """删除用户。"""
        self.db.delete(obj)
        self.db.commit()

    # ---------- 咨询师档案 ----------
    def list_counselors(
        self, page: int = 1, page_size: int = 10, keyword: Optional[str] = None
    ) -> tuple[list[Counselor], int]:
        """分页查询咨询师档案（关联 users 表，仅返回启用账号）。"""
        stmt = select(Counselor).join(User, Counselor.user_id == User.id)
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(
                or_(
                    Counselor.real_name.like(like),
                    Counselor.title.like(like),
                    Counselor.specialty.like(like),
                )
            )

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(Counselor.id.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return list(rows), total

    def get_counselor_by_user_id(self, user_id: int) -> Optional[Counselor]:
        """按关联用户 ID 查询咨询师档案。"""
        return self.db.scalar(select(Counselor).where(Counselor.user_id == user_id))

    def get_counselor_by_id(self, counselor_id: int) -> Optional[Counselor]:
        """按主键查询咨询师档案。"""
        return self.db.get(Counselor, counselor_id)

    def create_counselor(self, obj: Counselor) -> Counselor:
        """新增咨询师档案。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete_counselor(self, obj: Counselor) -> None:
        """删除咨询师档案。"""
        self.db.delete(obj)
        self.db.commit()
