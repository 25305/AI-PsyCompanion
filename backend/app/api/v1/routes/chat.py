"""AI 陪伴对话接口：SSE 流式回复与停止生成。"""

import json
import logging
from typing import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.response import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.chat import ChatStopRequest, ChatStreamRequest
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["AI 对话"])
logger = logging.getLogger("app.api.chat")

# SSE 响应头：禁用缓存与 Nginx 缓冲，保证逐字下发
SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering": "no",
}


def _format_sse(event: str, data: dict) -> str:
    """把 (事件名, 数据) 格式化为 SSE 报文。"""
    payload = json.dumps(data, ensure_ascii=False, default=str)
    return f"event: {event}\ndata: {payload}\n\n"


@router.post("/stream", summary="流式对话（SSE）")
def stream_chat(
    payload: ChatStreamRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """返回 text/event-stream，事件名取值 delta / tool / ref / done / error。"""

    async def event_generator() -> AsyncIterator[str]:
        service = ChatService(db)
        try:
            async for event, data in service.stream_reply(
                current_user, payload.conversation_id, payload.content
            ):
                yield _format_sse(event, data)
        except AppException as exc:
            # 响应已经开始下发，无法再交给全局异常处理，改为发送 error 事件
            logger.warning("对话流式回复中断: %s", exc.message)
            yield _format_sse("error", {"code": exc.code, "message": exc.message})

    return StreamingResponse(
        event_generator(), media_type="text/event-stream", headers=SSE_HEADERS
    )


@router.post("/stop", summary="停止生成")
def stop_chat(
    payload: ChatStopRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """中断当前会话正在进行的流式回复。"""
    stopped = ChatService(db).stop(current_user, payload.conversation_id)
    return success({"stopped": bool(stopped)}, message="已停止生成" if stopped else "当前没有生成中的回复")
