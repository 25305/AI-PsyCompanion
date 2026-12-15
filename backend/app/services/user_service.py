"""用户业务逻辑：个人资料、密码、用户管理与咨询师管理。"""

from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import AuthError, BadRequestError, NotFoundError
from app.core.logging import get_logger
from app.core.security import hash_password, verify_password
from app.models import Counselor
from app.repositories.user_repository import UserRepository
from app.services import build_model, normalize_page

logger = get_logger("app.services.user")

# 允许用户自助修改的字段白名单，避免越权改 role / status
PROFILE_EDITABLE_FIELDS = ("nickname", "avatar", "gender", "age")


class UserService:
    """用户与咨询师管理。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)

    # ---------- 当前用户 ----------
    def get_profile(self, user):
        """返回当前登录用户资料。"""
        return user

    def update_profile(self, user, payload):
        """更新个人资料。"""
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        data = {k: v for k, v in data.items() if k in PROFILE_EDITABLE_FIELDS}
        if not data:
            raise BadRequestError("没有可更新的字段")
        return self.user_repo.update(user, data)

    def change_password(self, user, old_password: str, new_password: str):
        """修改密码，需校验旧密码。"""
        if not new_password or len(new_password) < 6:
            raise BadRequestError("新密码长度至少 6 位")
        if not verify_password(old_password or "", getattr(user, "password_hash", "")):
            raise AuthError("原密码不正确")
        if old_password == new_password:
            raise BadRequestError("新密码不能与原密码相同")

        logger.info("用户修改密码: id=%s", getattr(user, "id", None))
        return self.user_repo.update(user, {"password_hash": hash_password(new_password)})

    # ---------- 管理端 ----------
    def list_users(
        self,
        page: int = 1,
        page_size: int = 10,
        role: Optional[str] = None,
        keyword: Optional[str] = None,
    ):
        """分页查询用户，返回 (items, total)。"""
        filters: dict = {}
        if role:
            filters["role"] = role
        if keyword:
            filters["keyword"] = keyword.strip()
        return normalize_page(
            self.user_repo.list(page=page, page_size=page_size, **filters)
        )

    def set_status(self, user_id: int, status: int):
        """启用 / 禁用用户。"""
        if status not in (0, 1):
            raise BadRequestError("状态值不合法，仅支持 0（禁用）或 1（启用）")
        user = self.user_repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError("用户不存在")
        return self.user_repo.update(user, {"status": status})

    # ---------- 咨询师 ----------
    def list_counselors(
        self,
        page: int = 1,
        page_size: int = 10,
        keyword: Optional[str] = None,
    ):
        """分页查询咨询师列表。"""
        return normalize_page(
            self.user_repo.list_counselors(
                page=page, page_size=page_size, keyword=(keyword or "").strip() or None
            )
        )

    def create_counselor(self, data: dict):
        """新增咨询师档案。"""
        if not data or not data.get("user_id"):
            raise BadRequestError("缺少关联用户 user_id")
        if not (data.get("real_name") or "").strip():
            raise BadRequestError("咨询师真实姓名不能为空")
        if self.user_repo.get_counselor_by_user_id(data["user_id"]) is not None:
            raise BadRequestError("该用户已存在咨询师档案")

        # TODO: 补充资质证书、擅长领域、可预约时段等字段的校验
        counselor = self.user_repo.create_counselor(build_model(Counselor, data))
        logger.info("新增咨询师档案: user_id=%s", data["user_id"])
        return counselor

    def update_counselor(self, counselor_id: int, data: dict):
        """更新咨询师档案。"""
        counselor = self.user_repo.get_counselor_by_id(counselor_id)
        if counselor is None:
            raise NotFoundError("咨询师不存在")
        if not data:
            raise BadRequestError("没有可更新的字段")
        return self.user_repo.update(counselor, dict(data))

    def delete_counselor(self, counselor_id: int) -> None:
        """删除咨询师档案。"""
        counselor = self.user_repo.get_counselor_by_id(counselor_id)
        if counselor is None:
            raise NotFoundError("咨询师不存在")
        self.user_repo.delete_counselor(counselor)
