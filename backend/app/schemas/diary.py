"""情绪日记相关的请求与响应模型。"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PageQuery


class DiaryCreate(BaseModel):
    """新建情绪日记。"""

    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(max_length=128, description="日记标题")
    content: str = Field(min_length=1, description="日记正文")
    emotion_primary: Optional[str] = Field(
        default=None, alias="emotionPrimary", max_length=32, description="主要情绪，不传则由后端自动分析"
    )
    emotion_secondary: Optional[str] = Field(
        default=None, alias="emotionSecondary", max_length=32, description="次要情绪"
    )
    intensity: float = Field(default=0.5, ge=0, le=1, description="情绪强度，0-1")
    stress_source: Optional[str] = Field(
        default=None, alias="stressSource", max_length=64, description="压力来源"
    )
    support_need: Optional[str] = Field(
        default=None, alias="supportNeed", max_length=64, description="期待的支持方式"
    )
    trigger_event: Optional[str] = Field(
        default=None, alias="triggerEvent", max_length=255, description="触发事件"
    )
    tags: Optional[str] = Field(default=None, max_length=255, description="标签，逗号分隔")
    diary_date: date = Field(alias="diaryDate", description="日记所属日期")


class DiaryUpdate(BaseModel):
    """更新情绪日记（字段全部可选）。"""

    model_config = ConfigDict(populate_by_name=True)

    title: Optional[str] = Field(default=None, max_length=128, description="日记标题")
    content: Optional[str] = Field(default=None, description="日记正文")
    emotion_primary: Optional[str] = Field(
        default=None, alias="emotionPrimary", max_length=32, description="主要情绪"
    )
    emotion_secondary: Optional[str] = Field(
        default=None, alias="emotionSecondary", max_length=32, description="次要情绪"
    )
    intensity: Optional[float] = Field(default=None, ge=0, le=1, description="情绪强度")
    stress_source: Optional[str] = Field(
        default=None, alias="stressSource", max_length=64, description="压力来源"
    )
    support_need: Optional[str] = Field(
        default=None, alias="supportNeed", max_length=64, description="期待的支持方式"
    )
    trigger_event: Optional[str] = Field(
        default=None, alias="triggerEvent", max_length=255, description="触发事件"
    )
    tags: Optional[str] = Field(default=None, max_length=255, description="标签")
    diary_date: Optional[date] = Field(
        default=None, alias="diaryDate", description="日记所属日期"
    )


class DiaryOut(BaseModel):
    """情绪日记输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    user_id: int = Field(alias="userId")
    title: str
    content: str
    emotion_primary: str = Field(alias="emotionPrimary")
    emotion_secondary: Optional[str] = Field(default=None, alias="emotionSecondary")
    intensity: float = 0.5
    stress_source: Optional[str] = Field(default=None, alias="stressSource")
    support_need: Optional[str] = Field(default=None, alias="supportNeed")
    trigger_event: Optional[str] = Field(default=None, alias="triggerEvent")
    tags: Optional[str] = None
    diary_date: Optional[date] = Field(default=None, alias="diaryDate")
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")
    updated_at: Optional[datetime] = Field(default=None, alias="updatedAt")


class DiaryQuery(PageQuery):
    """日记列表查询参数。"""

    emotion: Optional[str] = Field(default=None, max_length=32, description="按主要情绪过滤")
    keyword: Optional[str] = Field(default=None, max_length=128, description="标题/内容关键词")
    start_date: Optional[date] = Field(default=None, alias="startDate", description="开始日期")
    end_date: Optional[date] = Field(default=None, alias="endDate", description="结束日期")
