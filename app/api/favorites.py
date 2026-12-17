"""收藏接口(任务 3-06):回复收藏与取消、收藏列表。"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from ..core.deps import PageQuery, get_current_user, page_params
from ..core.errors import bad_request, conflict, not_found
from ..database import get_db
from ..models import Favorite, Message, PsychResource, Session as ChatSession, User
from ..schemas.common import dt_str, ok, page_data

router = APIRouter(prefix="/favorites", tags=["收藏"])

FAVORITE_TYPES = ("message", "resource")


class FavoriteIn(BaseModel):
    favorite_type: str = Field(description="message(回复)/resource(心理资源)")
    target_id: int


def favorite_out(f: Favorite, target: dict | None) -> dict:
    return {
        "id": f.id,
        "favorite_type": f.favorite_type,
        "target_id": f.target_id,
        "target": target,
        "created_at": dt_str(f.created_at),
    }


@router.post("", summary="收藏(回复或心理资源)")
def add_favorite(
    body: FavoriteIn,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    if body.favorite_type not in FAVORITE_TYPES:
        raise bad_request("favorite_type 只能是 message 或 resource")
    if body.favorite_type == "message":
        # 只能收藏自己会话中的消息(联表校验归属,越权返回 404)
        msg = db.scalar(
            select(Message)
            .join(ChatSession, ChatSession.id == Message.session_id)
            .where(Message.id == body.target_id, ChatSession.user_id == user.id)
        )
        if msg is None:
            raise not_found("消息不存在")
    else:
        res = db.get(PsychResource, body.target_id)
        if res is None or res.status != 1:
            raise not_found("心理资源不存在")
    exists = db.scalar(
        select(Favorite).where(
            Favorite.user_id == user.id,
            Favorite.favorite_type == body.favorite_type,
            Favorite.target_id == body.target_id,
        )
    )
    if exists is not None:
        raise conflict("已收藏,请勿重复收藏")
    f = Favorite(user_id=user.id, favorite_type=body.favorite_type, target_id=body.target_id)
    db.add(f)
    db.commit()
    db.refresh(f)
    return ok(favorite_out(f, None), "收藏成功")


@router.delete("", summary="取消收藏")
def remove_favorite(
    body: FavoriteIn,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    f = db.scalar(
        select(Favorite).where(
            Favorite.user_id == user.id,
            Favorite.favorite_type == body.favorite_type,
            Favorite.target_id == body.target_id,
        )
    )
    if f is None:
        raise not_found("未收藏该内容")
    db.delete(f)
    db.commit()
    return ok(message="已取消收藏")


@router.get("", summary="收藏列表")
def list_favorites(
    favorite_type: str | None = None,
    query: PageQuery = Depends(page_params),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    stmt = select(Favorite).where(Favorite.user_id == user.id)
    if favorite_type is not None:
        if favorite_type not in FAVORITE_TYPES:
            raise bad_request("favorite_type 只能是 message 或 resource")
        stmt = stmt.where(Favorite.favorite_type == favorite_type)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Favorite.created_at.desc()).offset(query.offset).limit(query.page_size)).all()

    items = []
    for f in rows:
        target = None
        if f.favorite_type == "message":
            m = db.get(Message, f.target_id)
            if m is not None:
                target = {
                    "session_id": m.session_id,
                    "role": m.role,
                    "excerpt": m.content[:100],
                }
        else:
            r = db.get(PsychResource, f.target_id)
            if r is not None:
                target = {"title": r.title, "category": r.category}
        items.append(favorite_out(f, target))
    return ok(page_data(total or 0, items, query.page, query.page_size))
