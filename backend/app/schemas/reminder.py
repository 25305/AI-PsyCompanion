"""提醒相关的请求与响应模型。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ReminderCreate(BaseModel):
    """新建提醒。"""

    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(max_length=128, description="提醒标题")
    content: Optional[str] = Field(default=None, max_length=255, description="提醒内容")
    remind_type: str = Field(
        default="exercise",
        alias="remindType",
        description="提醒类型：diary/exercise/custom",
    )
    remind_at: datetime = Field(alias="remindAt", description="提醒时间")
    repeat_rule: str = Field(default="none", alias="repeatRule", description="重复规则")


class ReminderUpdate(BaseModel):
    """更新提醒（字段全部可选）。"""

    model_config = ConfigDict(populate_by_name=True)

    title: Optional[str] = Field(default=None, max_length=128, description="提醒标题")
    content: Optional[str] = Field(default=None, max_length=255, description="提醒内容")
    remind_type: Optional[str] = Field(default=None, alias="remindType", description="提醒类型")
    remind_at: Optional[datetime] = Field(default=None, alias="remindAt", description="提醒时间")
    repeat_rule: Optional[str] = Field(default=None, alias="repeatRule", description="重复规则")
    status: Optional[str] = Field(default=None, description="状态：pending/done/cancelled")


class ReminderOut(BaseModel):
    """提醒输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    user_id: int = Field(alias="userId")
    title: str
    content: Optional[str] = None
    remind_type: str = Field(default="exercise", alias="remindType")
    remind_at: Optional[datetime] = Field(default=None, alias="remindAt")
    repeat_rule: str = Field(default="none", alias="repeatRule")
    status: str = "pending"
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")
    updated_at: Optional[datetime] = Field(default=None, alias="updatedAt")
