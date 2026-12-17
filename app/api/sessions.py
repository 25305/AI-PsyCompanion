"""会话与消息接口(任务 3-04)。

- 会话创建、列表、重命名、删除;消息分页查询与写入
- 校验会话归属,禁止跨用户访问(越权一律返回 404,不泄露资源存在性)
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from ..core.deps import PageQuery, get_current_user, page_params
from ..core.errors import bad_request, not_found
from ..database import get_db
from ..models import Message, Session as ChatSession, User
from ..schemas.common import dt_str, ok, page_data

router = APIRouter(tags=["会话与消息"])

SESSION_TYPES = ("chat", "counseling")


class SessionCreate(BaseModel):
    title: str = Field(default="新的对话", max_length=100)
    session_type: str = Field(default="chat")


class SessionUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=100)


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
    role: str = Field(default="user")


def get_owned_session(db: DbSession, session_id: int, user: User) -> ChatSession:
    s = db.get(ChatSession, session_id)
    if s is None or s.user_id != user.id:
        raise not_found("会话不存在")
    return s


def session_out(s: ChatSession, message_count: int = 0) -> dict:
    return {
        "id": s.id,
        "user_id": s.user_id,
        "title": s.title,
        "session_type": s.session_type,
        "counselor_id": s.counselor_id,
        "status": s.status,
        "message_count": message_count,
        "created_at": dt_str(s.created_at),
        "updated_at": dt_str(s.updated_at),
    }


def message_out(m: Message) -> dict:
    return {
        "id": m.id,
        "session_id": m.session_id,
        "role": m.role,
        "content": m.content,
        "content_type": m.content_type,
        "referenced_chunks": m.referenced_chunks,
        "created_at": dt_str(m.created_at),
    }


@router.post("/sessions", summary="创建会话")
def create_session(
    body: SessionCreate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    if body.session_type not in SESSION_TYPES:
        raise bad_request("session_type 只能是 chat 或 counseling")
    s = ChatSession(user_id=user.id, title=body.title.strip() or "新的对话", session_type=body.session_type)
    db.add(s)
    db.commit()
    db.refresh(s)
    return ok(session_out(s), "创建成功")


@router.get("/sessions", summary="会话列表(仅本人)")
def list_sessions(
    status: int | None = None,
    query: PageQuery = Depends(page_params),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    stmt = select(ChatSession).where(ChatSession.user_id == user.id)
    if status is not None:
        stmt = stmt.where(ChatSession.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(ChatSession.created_at.desc()).offset(query.offset).limit(query.page_size)
    ).all()
    ids = [r.id for r in rows]
    counts: dict[int, int] = {}
    if ids:
        cnt_rows = db.execute(
            select(Message.session_id, func.count(Message.id)).where(Message.session_id.in_(ids)).group_by(Message.session_id)
        ).all()
        counts = {sid: c for sid, c in cnt_rows}
    items = [session_out(r, counts.get(r.id, 0)) for r in rows]
    return ok(page_data(total or 0, items, query.page, query.page_size))


@router.get("/sessions/{session_id}", summary="会话详情")
def get_session(
    session_id: int,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    s = get_owned_session(db, session_id, user)
    count = db.scalar(select(func.count()).select_from(Message).where(Message.session_id == s.id))
    return ok(session_out(s, count or 0))


@router.put("/sessions/{session_id}", summary="重命名会话")
def rename_session(
    session_id: int,
    body: SessionUpdate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    s = get_owned_session(db, session_id, user)
    s.title = body.title.strip()
    db.commit()
    return ok(session_out(s), "修改成功")


@router.delete("/sessions/{session_id}", summary="删除会话(级联删除消息)")
def delete_session(
    session_id: int,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    s = get_owned_session(db, session_id, user)
    db.delete(s)
    db.commit()
    return ok(message="删除成功")


@router.get("/sessions/{session_id}/messages", summary="消息分页查询(最新在前)")
def list_messages(
    session_id: int,
    query: PageQuery = Depends(page_params),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    get_owned_session(db, session_id, user)
    stmt = select(Message).where(Message.session_id == session_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(Message.created_at.desc(), Message.id.desc()).offset(query.offset).limit(query.page_size)
    ).all()
    items = [message_out(m) for m in rows]
    return ok(page_data(total or 0, items, query.page, query.page_size))


@router.post("/sessions/{session_id}/messages", summary="写入消息")
def create_message(
    session_id: int,
    body: MessageCreate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    s = get_owned_session(db, session_id, user)
    if body.role not in ("user", "assistant"):
        raise bad_request("role 只能是 user 或 assistant")
    if not body.content.strip():
        raise bad_request("消息内容不能为空")
    m = Message(session_id=s.id, user_id=user.id, role=body.role, content=body.content.strip())
    db.add(m)
    db.commit()
    db.refresh(m)
    return ok(message_out(m), "写入成功")
