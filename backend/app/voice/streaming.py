"""语音流式推送：优先使用 TTS 真流式接口，并做本地音频缓存。

流程：
1. 命中内存缓存 -> 直接按分片推送；
2. 未命中 -> 调用 ``TTSClient.stream_synthesize`` 边合成边推送；
3. 真流式不可用（服务只支持一次性合成）-> 回退 ``TTSClient.synthesize``。
"""

from collections import OrderedDict
from typing import AsyncIterator, Dict, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import AppException, ModelNotConfiguredError, NotFoundError
from app.core.logging import get_logger
from app.voice.tts_client import TTSClient

logger = get_logger("app.voice.streaming")

# 默认分片大小（字节）
CHUNK_SIZE = 4096
# 内存缓存容量（条）：超出后按 FIFO 淘汰
CACHE_MAX_ITEMS = 20

# message_id -> 已合成的完整音频
_AUDIO_CACHE: "OrderedDict[int, bytes]" = OrderedDict()


def _cache_get(message_id: int) -> Optional[bytes]:
    """读取缓存（命中后刷新顺序）。"""
    audio = _AUDIO_CACHE.get(int(message_id))
    if audio is not None:
        _AUDIO_CACHE.move_to_end(int(message_id))
    return audio


def _cache_put(message_id: int, audio: bytes) -> None:
    """写入缓存并淘汰最旧条目。"""
    if not audio:
        return
    _AUDIO_CACHE[int(message_id)] = audio
    _AUDIO_CACHE.move_to_end(int(message_id))
    while len(_AUDIO_CACHE) > CACHE_MAX_ITEMS:
        _AUDIO_CACHE.popitem(last=False)


def clear_audio_cache() -> None:
    """清空音频缓存（测试与运维使用）。"""
    _AUDIO_CACHE.clear()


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
    """按分片产出音频字节流。"""
    size = max(512, int(chunk_size or CHUNK_SIZE))

    # 1. 缓存优先，避免重复合成消耗额度
    cached = _cache_get(message_id)
    if cached:
        for start in range(0, len(cached), size):
            yield cached[start : start + size]
        return

    text = _load_message_text(message_id, db)
    if not text.strip():
        logger.info("消息 %s 内容为空，跳过语音合成", message_id)
        return

    client = TTSClient()
    collected: bytearray = bytearray()

    # 2. 真流式：边合成边下发
    try:
        async for chunk in client.stream_synthesize(text, chunk_size=size):
            collected.extend(chunk)
            yield chunk
    except ModelNotConfiguredError:
        # 未配置服务：直接抛出，由全局异常处理给出明确提示
        raise
    except AppException as exc:
        logger.info("流式合成不可用（%s），回退为整体合成后分片", exc.message)

    if collected:
        _cache_put(message_id, bytes(collected))
        return

    # 3. 回退：一次性合成后分片推送
    audio = await client.synthesize(text)
    _cache_put(message_id, audio)
    for start in range(0, len(audio), size):
        yield audio[start : start + size]
