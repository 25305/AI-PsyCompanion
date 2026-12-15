"""语音接口：文本合成 MP3 与按消息获取音频流。"""

from fastapi import APIRouter, Depends, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from app.core.exceptions import BadRequestError, ModelNotConfiguredError
from app.core.security import get_current_user
from app.voice.streaming import stream_audio
from app.voice.tts_client import TTSClient

router = APIRouter(prefix="/voice", tags=["语音"])

AUDIO_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


class VoiceSynthesizeRequest(BaseModel):
    """语音合成请求体。"""

    model_config = ConfigDict(populate_by_name=True)

    message_id: int = Field(..., alias="messageId", description="消息 ID")
    text: str | None = Field(None, description="待合成文本")


@router.post("/synthesize", summary="文本转语音")
async def synthesize(
    payload: VoiceSynthesizeRequest, current_user=Depends(get_current_user)
) -> Response:
    """把文本合成为 MP3 音频；未配置 TTS 时返回 50002。"""
    text = (payload.text or "").strip()
    if not text:
        raise BadRequestError("待合成文本不能为空")

    client = TTSClient()
    if not client.available:
        raise ModelNotConfiguredError("语音合成服务未配置，请先在 .env 中填写 TTS 配置")

    audio = await client.synthesize(text)
    return Response(content=audio, media_type="audio/mpeg", headers=AUDIO_HEADERS)


@router.get("/stream/{message_id}", summary="获取消息语音流")
def stream_message_audio(
    message_id: int, current_user=Depends(get_current_user)
) -> StreamingResponse:
    """按分片返回指定消息的语音音频。"""
    return StreamingResponse(
        stream_audio(message_id), media_type="audio/mpeg", headers=AUDIO_HEADERS
    )
