"""消息相关的请求与响应模型。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PageQuery


class MessageCreate(BaseModel):
    """发送消息。"""

    model_config = ConfigDict(populate_by_name=True)

    content: str = Field(min_length=1, description="消息内容")
    role: str = Field(default="user", description="角色：user/assistant/system")


class MessageOut(BaseModel):
    """消息输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    conversation_id: int = Field(alias="conversationId")
    role: str
    content: str
    emotion: Optional[str] = None
    risk_level: Optional[str] = Field(default=None, alias="riskLevel")
    tokens: int = 0
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")


class MessageListQuery(PageQuery):
    """消息列表查询参数。"""

    keyword: Optional[str] = Field(default=None, max_length=128, description="内容关键词")
