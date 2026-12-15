"""收藏接口：收藏资源、查看收藏列表与取消收藏。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import paginate, success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.favorite import FavoriteCreate, FavoriteOut
from app.services.favorite_service import FavoriteService

router = APIRouter(prefix="/favorites", tags=["收藏"])


@router.get("", summary="我的收藏列表")
def list_favorites(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    target_type: str | None = Query(None, alias="targetType", description="收藏类型筛选"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询当前用户的收藏。"""
    items, total = FavoriteService(db).list(
        current_user, page, page_size, target_type=target_type
    )
    data = [FavoriteOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.post("", summary="添加收藏")
def create_favorite(
    payload: FavoriteCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """收藏资源或内容，重复收藏由 Service 抛出冲突异常。"""
    favorite = FavoriteService(db).create(current_user, payload)
    return success(FavoriteOut.model_validate(favorite).model_dump(by_alias=True), message="收藏成功")


@router.delete("/{favorite_id}", summary="取消收藏")
def delete_favorite(
    favorite_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """删除一条收藏记录。"""
    FavoriteService(db).delete(current_user, favorite_id)
    return success(message="已取消收藏")
