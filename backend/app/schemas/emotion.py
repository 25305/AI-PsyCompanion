"""情绪识别、情绪记录与情绪统计相关的模型。"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PageQuery


class EmotionResult(BaseModel):
    """情绪识别结果（大模型结构化输出）。"""

    model_config = ConfigDict(populate_by_name=True)

    emotion: str = Field(description="主要情绪，如 焦虑")
    intensity: float = Field(default=0.5, ge=0, le=1, description="情绪强度，0-1")
    stress_source: Optional[str] = Field(
        default=None, alias="stressSource", description="压力来源"
    )
    support_need: Optional[str] = Field(
        default=None, alias="supportNeed", description="期待的支持方式"
    )
    risk_level: str = Field(default="none", alias="riskLevel", description="风险等级")
    reason: str = Field(default="", description="判断依据")


class EmotionRecordOut(BaseModel):
    """情绪记录输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    user_id: int = Field(alias="userId")
    diary_id: Optional[int] = Field(default=None, alias="diaryId")
    conversation_id: Optional[int] = Field(default=None, alias="conversationId")
    message_id: Optional[int] = Field(default=None, alias="messageId")
    emotion: str
    intensity: float = 0.5
    stress_source: Optional[str] = Field(default=None, alias="stressSource")
    support_need: Optional[str] = Field(default=None, alias="supportNeed")
    source: str = "chat"
    recorded_at: Optional[datetime] = Field(default=None, alias="recordedAt")
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")


class EmotionQuery(PageQuery):
    """情绪记录列表查询参数。"""

    emotion: Optional[str] = Field(default=None, max_length=32, description="按情绪过滤")
    start_date: Optional[date] = Field(default=None, alias="startDate", description="开始日期")
    end_date: Optional[date] = Field(default=None, alias="endDate", description="结束日期")


class EmotionTrendPoint(BaseModel):
    """趋势图上的一个数据点。"""

    model_config = ConfigDict(populate_by_name=True)

    date: str = Field(description="日期，格式 YYYY-MM-DD")
    score: float = Field(default=0.0, description="当日情绪得分")
    count: int = Field(default=0, description="当日记录条数")


class EmotionTrendResult(BaseModel):
    """情绪趋势结果。"""

    model_config = ConfigDict(populate_by_name=True)

    range: str = Field(default="7d", description="统计区间，如 7d/30d")
    points: list[EmotionTrendPoint] = Field(default_factory=list, description="趋势数据点")


class EmotionCategoryItem(BaseModel):
    """情绪分类占比项。"""

    model_config = ConfigDict(populate_by_name=True)

    emotion: str = Field(description="情绪名称")
    count: int = Field(default=0, description="出现次数")
    percent: float = Field(default=0.0, description="占比，0-100")


class EmotionCategoryResult(BaseModel):
    """情绪分类占比结果。"""

    model_config = ConfigDict(populate_by_name=True)

    items: list[EmotionCategoryItem] = Field(default_factory=list, description="分类明细")
    total: int = Field(default=0, description="记录总数")
