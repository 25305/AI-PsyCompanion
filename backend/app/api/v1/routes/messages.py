"""会话消息接口：分页查看历史消息与追加消息。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import paginate, success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.message import MessageCreate, MessageOut
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["消息"])


@router.get("/{conversation_id}/messages", summary="历史消息列表")
def list_messages(
    conversation_id: int,
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize", description="每页条数"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询指定会话的消息记录。"""
    items, total = ConversationService(db).list_messages(
        current_user, conversation_id, page, page_size
    )
    data = [MessageOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.post("/{conversation_id}/messages", summary="追加一条消息")
def create_message(
    conversation_id: int,
    payload: MessageCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """在会话中追加用户消息（AI 回复由 /chat/stream 流式写入）。"""
    message = ConversationService(db).append_message(current_user, conversation_id, payload)
    return success(MessageOut.model_validate(message).model_dump(by_alias=True), message="已发送")
