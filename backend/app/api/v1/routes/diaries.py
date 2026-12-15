"""情绪日记接口：增删改查与筛选。"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import paginate, success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.diary import DiaryCreate, DiaryOut, DiaryUpdate
from app.services.diary_service import DiaryService

router = APIRouter(prefix="/diaries", tags=["情绪日记"])


@router.get("", summary="我的日记列表")
def list_diaries(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    emotion: str | None = Query(None, description="主情绪筛选"),
    start_date: datetime | None = Query(None, alias="startDate", description="起始日期"),
    end_date: datetime | None = Query(None, alias="endDate", description="结束日期"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """按情绪与日期范围分页查询当前用户的日记。"""
    items, total = DiaryService(db).list(
        current_user,
        page,
        page_size,
        emotion=emotion,
        start_date=start_date,
        end_date=end_date,
    )
    data = [DiaryOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.post("", summary="写日记")
def create_diary(
    payload: DiaryCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """新增一条情绪日记。"""
    diary = DiaryService(db).create(current_user, payload)
    return success(DiaryOut.model_validate(diary).model_dump(by_alias=True), message="日记已保存")


@router.get("/{diary_id}", summary="日记详情")
def get_diary(
    diary_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """查询单条日记。"""
    diary = DiaryService(db).get(current_user, diary_id)
    return success(DiaryOut.model_validate(diary).model_dump(by_alias=True))


@router.put("/{diary_id}", summary="编辑日记")
def update_diary(
    diary_id: int,
    payload: DiaryUpdate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """修改日记内容。"""
    diary = DiaryService(db).update(current_user, diary_id, payload)
    return success(DiaryOut.model_validate(diary).model_dump(by_alias=True), message="日记已更新")


@router.delete("/{diary_id}", summary="删除日记")
def delete_diary(
    diary_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """删除单条日记。"""
    DiaryService(db).delete(current_user, diary_id)
    return success(message="日记已删除")
