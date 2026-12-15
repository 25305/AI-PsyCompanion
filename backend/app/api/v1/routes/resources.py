"""心理资源接口（用户端只读）。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import paginate, success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.resource import ResourceOut
from app.services.resource_service import ResourceService

router = APIRouter(prefix="/resources", tags=["心理资源"])


@router.get("", summary="资源列表")
def list_resources(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    category: str | None = Query(None, description="分类筛选"),
    keyword: str | None = Query(None, description="标题关键字"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询已上架的心理资源。"""
    items, total = ResourceService(db).list(page, page_size, category=category, keyword=keyword)
    data = [ResourceOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.get("/{resource_id}", summary="资源详情")
def get_resource(
    resource_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """查询单条资源详情。"""
    resource = ResourceService(db).get(resource_id)
    return success(ResourceOut.model_validate(resource).model_dump(by_alias=True))
