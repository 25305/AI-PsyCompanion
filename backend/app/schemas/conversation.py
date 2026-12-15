"""会话相关的请求与响应模型。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    """创建会话。"""

    model_config = ConfigDict(populate_by_name=True)

    title: Optional[str] = Field(default=None, max_length=128, description="会话标题")
    counselor_id: Optional[int] = Field(
        default=None, alias="counselorId", description="咨询师 ID，普通对话为空"
    )
    type: str = Field(default="normal", description="会话类型：normal/counseling")


class ConversationUpdate(BaseModel):
    """更新会话（字段全部可选）。"""

    model_config = ConfigDict(populate_by_name=True)

    title: Optional[str] = Field(default=None, max_length=128, description="会话标题")
    status: Optional[int] = Field(default=None, description="状态：1 进行中 / 0 已结束")
    summary: Optional[str] = Field(default=None, description="会话摘要")


class ConversationOut(BaseModel):
    """会话信息输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    user_id: int = Field(alias="userId")
    counselor_id: Optional[int] = Field(default=None, alias="counselorId")
    title: str
    type: str = "normal"
    status: int = 1
    summary: Optional[str] = None
    message_count: int = Field(default=0, alias="messageCount")
    last_message_at: Optional[datetime] = Field(default=None, alias="lastMessageAt")
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")
    updated_at: Optional[datetime] = Field(default=None, alias="updatedAt")
