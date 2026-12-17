"""心理资源接口(任务 3-06):列表、详情与上下架状态过滤;管理端增删改。"""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from ..core.deps import PageQuery, get_current_user, page_params, require_admin
from ..core.errors import bad_request, not_found
from ..database import get_db
from ..models import PsychResource, User
from ..schemas.common import dt_str, ok, page_data

router = APIRouter(tags=["心理资源"])


class ResourceCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=50)
    content: str = Field(default="")
    cover: str | None = Field(default=None, max_length=255)
    status: int = Field(default=1, ge=0, le=1)


class ResourceUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    content: str | None = None
    cover: str | None = Field(default=None, max_length=255)
    status: int | None = Field(default=None, ge=0, le=1)  # 1 上架 / 0 下架


def resource_summary(r: PsychResource) -> dict:
    return {
        "id": r.id,
        "title": r.title,
        "category": r.category,
        "cover": r.cover,
        "status": r.status,
        "view_count": r.view_count,
        "created_at": dt_str(r.created_at),
        "updated_at": dt_str(r.updated_at),
    }


def resource_detail(r: PsychResource) -> dict:
    return {**resource_summary(r), "content": r.content}


@router.get("/resources", summary="心理资源列表(上架状态过滤)")
def list_resources(
    category: str | None = None,
    status: int | None = Query(default=None, ge=0, le=1),
    query: PageQuery = Depends(page_params),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    stmt = select(PsychResource)
    if user.role != "admin":
        # 普通用户只能看到上架资源,status 参数不放开下架数据
        stmt = stmt.where(PsychResource.status == 1)
    elif status is not None:
        stmt = stmt.where(PsychResource.status == status)
    if category is not None:
        stmt = stmt.where(PsychResource.category == category)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(PsychResource.created_at.desc(), PsychResource.id.desc()).offset(query.offset).limit(query.page_size)
    ).all()
    return ok(page_data(total or 0, [resource_summary(r) for r in rows], query.page, query.page_size))


@router.get("/resources/{resource_id}", summary="心理资源详情")
def get_resource(
    resource_id: int,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    r = db.get(PsychResource, resource_id)
    if r is None or (r.status != 1 and user.role != "admin"):
        raise not_found("心理资源不存在")
    if r.status == 1:
        r.view_count += 1
        db.commit()
        db.refresh(r)
    return ok(resource_detail(r))


@router.post("/admin/resources", summary="新增心理资源(管理员)")
def create_resource(
    body: ResourceCreate,
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    r = PsychResource(
        title=body.title.strip(),
        category=body.category.strip(),
        content=body.content,
        cover=body.cover,
        status=body.status,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return ok(resource_detail(r), "创建成功")


@router.put("/admin/resources/{resource_id}", summary="修改/上下架心理资源(管理员)")
def update_resource(
    resource_id: int,
    body: ResourceUpdate,
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    r = db.get(PsychResource, resource_id)
    if r is None:
        raise not_found("心理资源不存在")
    if body.title is not None:
        r.title = body.title.strip()
    if body.category is not None:
        r.category = body.category.strip()
    if body.content is not None:
        r.content = body.content
    if body.cover is not None:
        r.cover = body.cover
    if body.status is not None:
        r.status = body.status
    db.commit()
    db.refresh(r)
    return ok(resource_detail(r), "修改成功")


@router.delete("/admin/resources/{resource_id}", summary="删除心理资源(管理员)")
def delete_resource(
    resource_id: int,
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    r = db.get(PsychResource, resource_id)
    if r is None:
        raise not_found("心理资源不存在")
    db.delete(r)
    db.commit()
    return ok(message="删除成功")
