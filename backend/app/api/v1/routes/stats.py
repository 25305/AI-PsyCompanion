"""情绪统计接口：趋势与情绪分类占比。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.emotion import EmotionCategoryResult, EmotionTrendResult
from app.services.stats_service import StatsService

router = APIRouter(prefix="/stats", tags=["情绪统计"])


@router.get("/emotion-trend", summary="情绪趋势")
def emotion_trend(
    range_: str = Query("week", alias="range", pattern="^(week|month)$", description="统计区间：week/month"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """按周或按月返回情绪强度趋势。"""
    result = StatsService(db).emotion_trend(current_user, range=range_)
    return success(EmotionTrendResult.model_validate(result).model_dump(by_alias=True))


@router.get("/emotion-category", summary="情绪分类占比")
def emotion_category(
    current_user=Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    """返回各类情绪的占比统计。"""
    result = StatsService(db).emotion_category(current_user)
    return success(EmotionCategoryResult.model_validate(result).model_dump(by_alias=True))
