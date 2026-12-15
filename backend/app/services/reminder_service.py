"""提醒业务逻辑。"""

from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError, PermissionDeniedError
from app.models import Reminder
from app.repositories.reminder_repository import ReminderRepository
from app.services import build_model, normalize_page

# 允许的提醒类型
ALLOWED_REMIND_TYPES = ("diary", "exercise", "custom")


class ReminderService:
    """情绪提醒 / 日程提醒服务。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.reminder_repo = ReminderRepository(db)

    def create(self, user, payload):
        """创建提醒。"""
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        title = (data.get("title") or "").strip()
        if not title:
            raise BadRequestError("提醒标题不能为空")
        if not data.get("remind_at"):
            raise BadRequestError("提醒时间不能为空")
        remind_type = (data.get("remind_type") or "exercise").strip()
        if remind_type not in ALLOWED_REMIND_TYPES:
            raise BadRequestError("提醒类型不合法，仅支持 diary / exercise / custom")

        data["title"] = title
        data["remind_type"] = remind_type
        data["user_id"] = getattr(user, "id", None)
        data.setdefault("repeat_rule", "none")
        data.setdefault("status", "pending")

        reminder = self.reminder_repo.create(build_model(Reminder, data))
        # TODO: 到点推送（定时任务扫描 remind_at + WebSocket / 短信通知）
        return reminder

    def list(self, user, status: Optional[str] = None):
        """当前用户的提醒列表。"""
        return normalize_page(
            self.reminder_repo.list_by_user(
                getattr(user, "id"), status=(status or "").strip() or None
            )
        )

    def delete(self, user, reminder_id: int) -> None:
        """删除提醒。"""
        reminder = self._get_owned(user, reminder_id)
        self.reminder_repo.delete(reminder)

    def mark_done(self, user, reminder_id: int):
        """标记提醒为已完成。"""
        reminder = self._get_owned(user, reminder_id)
        if getattr(reminder, "status", None) == "done":
            return reminder
        return self.reminder_repo.update(reminder, {"status": "done"})

    # ---------- 内部工具 ----------
    def _get_owned(self, user, reminder_id: int):
        reminder = self.reminder_repo.get_by_id(reminder_id)
        if reminder is None:
            raise NotFoundError("提醒不存在")
        if getattr(reminder, "user_id", None) != getattr(user, "id", None):
            raise PermissionDeniedError("无权操作该提醒")
        return reminder
