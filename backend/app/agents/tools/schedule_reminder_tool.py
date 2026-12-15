"""创建提醒的工具。"""

from typing import Optional

from pydantic import BaseModel, Field

from app.agents.tools.base_tool import BaseTool, jsonable
from app.core.exceptions import BadRequestError, NotFoundError
from app.db.session import SessionLocal
from app.models import User
from app.schemas.reminder import ReminderCreate
from app.services.reminder_service import ReminderService


class ScheduleReminderArgs(BaseModel):
    """入参模型。"""

    title: str = Field(..., min_length=1, max_length=100, description="提醒标题")
    content: Optional[str] = Field(None, description="提醒正文")
    remind_at: str = Field(..., description="提醒时间，格式 YYYY-MM-DD HH:MM:SS")
    remind_type: str = Field("exercise", description="提醒类型：diary / exercise / custom")
    repeat_rule: Optional[str] = Field(None, description="重复规则，如 daily / weekly")
    user_id: Optional[int] = Field(None, description="用户 ID，由 Agent 自动注入")


class ScheduleReminderTool(BaseTool):
    """创建情绪 / 日程提醒。"""

    name = "schedule_reminder"
    description = "为用户创建一条定时提醒（如情绪打卡、日记记录、放松练习）"
    args_model = ScheduleReminderArgs
    parameters_schema = ScheduleReminderArgs.model_json_schema()

    async def run(self, **kwargs) -> dict:
        args = self.validate_args(kwargs)
        user_id = args.get("user_id")
        if not user_id:
            raise BadRequestError("创建提醒需要用户上下文（user_id）")

        db = SessionLocal()
        try:
            user = db.get(User, int(user_id))
            if user is None:
                raise NotFoundError("用户不存在")

            payload_kwargs = {
                "title": args["title"],
                "content": args.get("content"),
                "remind_type": args.get("remind_type") or "exercise",
                "remind_at": args["remind_at"],
            }
            if args.get("repeat_rule"):
                payload_kwargs["repeat_rule"] = args["repeat_rule"]

            reminder = ReminderService(db).create(user, ReminderCreate(**payload_kwargs))
            return jsonable(
                {
                    "reminder_id": getattr(reminder, "id", None),
                    "title": getattr(reminder, "title", args["title"]),
                    "remind_at": getattr(reminder, "remind_at", args["remind_at"]),
                    "status": getattr(reminder, "status", "pending"),
                }
            )
        finally:
            db.close()
