"""会话接口：创建、列表、详情、重命名与删除。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import paginate, success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.conversation import ConversationCreate, ConversationOut, ConversationUpdate
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["会话"])


@router.post("", summary="新建会话")
def create_conversation(
    payload: ConversationCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """为当前用户创建一个新的对话会话。"""
    conversation = ConversationService(db).create(current_user, payload)
    return success(
        ConversationOut.model_validate(conversation).model_dump(by_alias=True),
        message="会话已创建",
    )


@router.get("", summary="我的会话列表")
def list_conversations(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    keyword: str | None = Query(None, description="标题关键字"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询当前用户的会话。"""
    items, total = ConversationService(db).list(current_user, page, page_size, keyword=keyword)
    data = [ConversationOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.get("/{conversation_id}", summary="会话详情")
def get_conversation(
    conversation_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """查询单个会话，越权由 Service 抛出异常。"""
    conversation = ConversationService(db).get(current_user, conversation_id)
    return success(ConversationOut.model_validate(conversation).model_dump(by_alias=True))


@router.patch("/{conversation_id}", summary="更新会话")
def update_conversation(
    conversation_id: int,
    payload: ConversationUpdate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """修改会话标题等属性。"""
    conversation = ConversationService(db).update(current_user, conversation_id, payload)
    return success(
        ConversationOut.model_validate(conversation).model_dump(by_alias=True),
        message="会话已更新",
    )


@router.delete("/{conversation_id}", summary="删除会话")
def delete_conversation(
    conversation_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """删除会话及其消息。"""
    ConversationService(db).delete(current_user, conversation_id)
    return success(message="会话已删除")
