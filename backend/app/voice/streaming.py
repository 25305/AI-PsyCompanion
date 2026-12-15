"""语音流式推送：把合成音频按固定分片大小逐段推给前端。"""

from typing import AsyncIterator, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.voice.tts_client import TTSClient

logger = get_logger("app.voice.streaming")

# 默认分片大小（字节）
CHUNK_SIZE = 4096


def _load_message_text(message_id: int, db: Optional[Session] = None) -> str:
    """读取待合成的消息文本。"""
    from app.models import Message

    own_session = db is None
    session = db or _build_session()
    try:
        message = session.get(Message, int(message_id))
        if message is None:
            raise NotFoundError("消息不存在")
        return getattr(message, "content", "") or ""
    finally:
        if own_session:
            session.close()


def _build_session() -> Session:
    """延迟创建会话，避免模块导入时连接数据库。"""
    from app.db.session import SessionLocal

    return SessionLocal()


async def stream_audio(
    message_id: int,
    db: Optional[Session] = None,
    chunk_size: int = CHUNK_SIZE,
) -> AsyncIterator[bytes]:
    """按分片产出音频字节流。

    TODO: 接入真实 TTS 流式接口（边合成边推送），当前为「整体合成 + 分片推送」，
          长文本首包延迟较高；也可改为缓存音频到对象存储后按 Range 请求返回。
    """
    text = _load_message_text(message_id, db)
    if not text.strip():
        logger.info("消息 %s 内容为空，跳过语音合成", message_id)
        return

    # 未配置 TTS 时会抛 ModelNotConfiguredError（由全局异常处理转换）
    audio = await TTSClient().synthesize(text)

    size = max(512, int(chunk_size or CHUNK_SIZE))
    for start in range(0, len(audio), size):
        yield audio[start : start + size]
