"""情绪接口：情绪记录查询与实时情绪分析。"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.response import paginate, success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.emotion import EmotionRecordOut, EmotionResult
from app.services.emotion_service import EmotionService

router = APIRouter(prefix="/emotions", tags=["情绪"])


class EmotionAnalyzeRequest(BaseModel):
    """情绪分析请求体。"""

    text: str = Field(..., min_length=1, max_length=2000, description="待分析的文本内容")


@router.get("", summary="我的情绪记录")
def list_emotion_records(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询当前用户的情绪记录。"""
    items, total = EmotionService(db).list_records(current_user, page, page_size)
    data = [EmotionRecordOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.get("/{record_id}", summary="情绪记录详情")
def get_emotion_record(
    record_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """查询单条情绪记录。"""
    record = EmotionService(db).get_record(current_user, record_id)
    return success(EmotionRecordOut.model_validate(record).model_dump(by_alias=True))


@router.post("/analyze", summary="实时情绪分析")
def analyze_emotion(
    payload: EmotionAnalyzeRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """对输入文本做情绪识别，未配置模型时由全局异常处理返回 50002。"""
    result = EmotionService(db).analyze(payload.text)
    return success(EmotionResult.model_validate(result).model_dump(by_alias=True))
