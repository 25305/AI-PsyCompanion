"""收藏相关的请求与响应模型。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FavoriteCreate(BaseModel):
    """新增收藏。"""

    model_config = ConfigDict(populate_by_name=True)

    target_type: str = Field(
        alias="targetType",
        max_length=20,
        description="收藏对象类型：resource/message/knowledge",
    )
    target_id: int = Field(alias="targetId", description="收藏对象 ID")
    title: str = Field(max_length=128, description="标题快照")
    content: Optional[str] = Field(default=None, description="内容快照")
    remark: Optional[str] = Field(default=None, max_length=255, description="收藏备注")


class FavoriteOut(BaseModel):
    """收藏输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    user_id: int = Field(alias="userId")
    target_type: str = Field(alias="targetType")
    target_id: int = Field(alias="targetId")
    title: str
    content: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")
    updated_at: Optional[datetime] = Field(default=None, alias="updatedAt")
