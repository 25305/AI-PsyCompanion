"""心理资源相关的请求与响应模型。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PageQuery


class ResourceCreate(BaseModel):
    """新增资源（管理端）。"""

    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(max_length=128, description="资源标题")
    category: str = Field(max_length=32, description="资源分类")
    type: str = Field(default="article", description="类型：article/video/audio/course")
    summary: Optional[str] = Field(default=None, max_length=255, description="摘要")
    content: Optional[str] = Field(default=None, description="正文内容")
    cover_url: Optional[str] = Field(
        default=None, alias="coverUrl", max_length=255, description="封面图地址"
    )
    url: Optional[str] = Field(default=None, max_length=255, description="外部链接")
    duration: int = Field(default=0, ge=0, description="时长（秒）")
    tags: Optional[str] = Field(default=None, max_length=255, description="标签，逗号分隔")
    status: int = Field(default=1, description="状态：1 上架 / 0 下架")


class ResourceUpdate(BaseModel):
    """更新资源（字段全部可选）。"""

    model_config = ConfigDict(populate_by_name=True)

    title: Optional[str] = Field(default=None, max_length=128, description="资源标题")
    category: Optional[str] = Field(default=None, max_length=32, description="资源分类")
    type: Optional[str] = Field(default=None, description="资源类型")
    summary: Optional[str] = Field(default=None, max_length=255, description="摘要")
    content: Optional[str] = Field(default=None, description="正文内容")
    cover_url: Optional[str] = Field(
        default=None, alias="coverUrl", max_length=255, description="封面图地址"
    )
    url: Optional[str] = Field(default=None, max_length=255, description="外部链接")
    duration: Optional[int] = Field(default=None, ge=0, description="时长（秒）")
    tags: Optional[str] = Field(default=None, max_length=255, description="标签")
    status: Optional[int] = Field(default=None, description="状态")


class ResourceOut(BaseModel):
    """资源输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    title: str
    category: str
    type: str = "article"
    summary: Optional[str] = None
    content: Optional[str] = None
    cover_url: Optional[str] = Field(default=None, alias="coverUrl")
    url: Optional[str] = None
    duration: int = 0
    tags: Optional[str] = None
    view_count: int = Field(default=0, alias="viewCount")
    status: int = 1
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")
    updated_at: Optional[datetime] = Field(default=None, alias="updatedAt")


class ResourceQuery(PageQuery):
    """资源列表查询参数。"""

    category: Optional[str] = Field(default=None, max_length=32, description="按分类过滤")
    keyword: Optional[str] = Field(default=None, max_length=128, description="标题/摘要关键词")
