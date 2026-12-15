"""TTS 语音合成客户端。"""

from typing import AsyncIterator, Optional

import httpx

from app.core.config import settings
from app.core.exceptions import AppException, ModelNotConfiguredError
from app.core.logging import get_logger

logger = get_logger("app.voice.tts")

# 流式返回时的默认分片大小（字节）
STREAM_CHUNK_SIZE = 4096


class TTSClient:
    """语音合成客户端。

    不同厂商协议差异较大，这里按通用 HTTP POST 约定实现：
    请求 ``{TTS_BASE_URL}/tts``，返回音频二进制。
    TODO: 若接入具体厂商（如火山引擎 / Azure），需按厂商协议调整请求与鉴权方式。
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        voice: Optional[str] = None,
    ) -> None:
        self.base_url = (base_url or settings.TTS_BASE_URL or "").rstrip("/")
        self.api_key = settings.TTS_API_KEY if api_key is None else api_key
        self.voice = voice or settings.TTS_VOICE
        self.timeout_seconds = settings.MODEL_TIMEOUT_SECONDS

    @property
    def available(self) -> bool:
        """是否已配置 TTS 服务。"""
        return bool(self.base_url and self.api_key)

    async def synthesize(self, text: str, voice: Optional[str] = None) -> bytes:
        """把文本合成为音频字节。"""
        if not self.available:
            raise ModelNotConfiguredError(
                "语音合成服务未配置，请先在 .env 中填写 TTS_BASE_URL 与 TTS_API_KEY"
            )

        content = (text or "").strip()
        if not content:
            raise AppException("待合成的文本不能为空")

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    f"{self.base_url}/tts",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "text": content,
                        "voice": voice or self.voice,
                        "format": "mp3",
                    },
                )
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AppException("语音合成请求超时，请稍后重试") from exc
        except httpx.HTTPStatusError as exc:
            logger.warning("语音合成接口异常状态码: %s", exc.response.status_code)
            raise AppException("语音合成服务返回异常") from exc
        except httpx.HTTPError as exc:
            raise AppException(f"语音合成请求失败: {exc}") from exc

        audio = response.content or b""
        if not audio:
            raise AppException("语音合成返回空音频")
        return audio

    async def stream_synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        chunk_size: int = STREAM_CHUNK_SIZE,
    ) -> AsyncIterator[bytes]:
        """边合成边返回音频分片。

        约定请求 ``{TTS_BASE_URL}/tts/stream`` 返回音频流；若服务只实现一次性合成，
        上层（``app.voice.streaming``）会捕获异常并回退到 :meth:`synthesize`。
        """
        if not self.available:
            raise ModelNotConfiguredError(
                "语音合成服务未配置，请先在 .env 中填写 TTS_BASE_URL 与 TTS_API_KEY"
            )

        content = (text or "").strip()
        if not content:
            raise AppException("待合成的文本不能为空")

        size = max(512, int(chunk_size or STREAM_CHUNK_SIZE))
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/tts/stream",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "text": content,
                        "voice": voice or self.voice,
                        "format": "mp3",
                        "stream": True,
                    },
                ) as response:
                    if response.status_code >= 400:
                        await response.aread()
                        raise AppException(
                            f"语音合成流式接口异常（HTTP {response.status_code}）"
                        )
                    async for chunk in response.aiter_bytes(size):
                        if chunk:
                            yield chunk
        except AppException:
            raise
        except httpx.TimeoutException as exc:
            raise AppException("语音合成流式请求超时，请稍后重试") from exc
        except httpx.HTTPError as exc:
            logger.warning("语音合成流式请求失败: %s", exc)
            raise AppException(f"语音合成流式请求失败: {exc}") from exc
