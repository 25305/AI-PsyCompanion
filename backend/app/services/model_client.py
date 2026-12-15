"""大模型客户端：封装 OpenAI 兼容的 ``/chat/completions`` 接口。

- 未配置密钥时抛 :class:`ModelNotConfiguredError`，但不会影响模块导入；
- 统一处理超时、重试与异常转换；
- 支持普通对话与 SSE 流式对话。
"""

import json
from typing import AsyncIterator, List, Optional

import httpx

from app.core.config import settings
from app.core.exceptions import AppException, ModelNotConfiguredError
from app.core.logging import get_logger

logger = get_logger("app.services.model_client")


class ModelClient:
    """轻量级大模型客户端。"""

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        self.base_url = (base_url or settings.MODEL_BASE_URL or "").rstrip("/")
        self.api_key = settings.MODEL_API_KEY if api_key is None else api_key
        self.model = model or settings.MODEL_NAME
        self.timeout_seconds = settings.MODEL_TIMEOUT_SECONDS
        self.max_retries = max(0, settings.MODEL_MAX_RETRIES)
        self.temperature = settings.MODEL_TEMPERATURE

    # ---------- 基础属性 ----------
    @property
    def available(self) -> bool:
        """是否已配置可用的服务地址与密钥。"""
        return bool(self.base_url and self.api_key)

    def _endpoint(self) -> str:
        return f"{self.base_url}/chat/completions"

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _payload(
        self,
        messages: List[dict],
        temperature: Optional[float] = None,
        stream: bool = False,
        tools: Optional[List[dict]] = None,
        tool_choice: str = "auto",
    ) -> dict:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature if temperature is None else temperature,
            "stream": stream,
        }
        # function calling：仅在显式传入工具定义时附加，保持普通对话请求干净
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = tool_choice
        return payload

    def _ensure_available(self) -> None:
        """校验配置，未配置时抛业务异常。"""
        if not self.available:
            raise ModelNotConfiguredError(
                "大模型服务未配置，请先在 .env 中填写 MODEL_BASE_URL 与 MODEL_API_KEY"
            )

    @staticmethod
    def _extract_message(data: dict) -> dict:
        """取出非流式响应中的完整 message（含 tool_calls）。"""
        choices = (data or {}).get("choices") or []
        if not choices:
            return {}
        message = choices[0].get("message") or {}
        return message if isinstance(message, dict) else {}

    @staticmethod
    def _parse_sse_line(line: str) -> str:
        """解析单行 SSE 数据，返回增量文本（无内容返回空串）。"""
        if not line or not line.startswith("data:"):
            return ""
        payload = line[len("data:") :].strip()
        if not payload or payload == "[DONE]":
            return ""
        try:
            data = json.loads(payload)
        except ValueError:
            return ""
        choices = data.get("choices") or []
        if not choices:
            return ""
        delta = choices[0].get("delta") or {}
        return delta.get("content") or ""

    # ---------- 对话 ----------
    async def chat_raw(
        self,
        messages: List[dict],
        temperature: Optional[float] = None,
        tools: Optional[List[dict]] = None,
        tool_choice: str = "auto",
    ) -> dict:
        """非流式对话，返回完整 message（含 content 与 tool_calls）。

        传入 ``tools`` 时即可用于 function calling，由模型决定调用哪个工具。
        """
        self._ensure_available()
        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    response = await client.post(
                        self._endpoint(),
                        headers=self._headers(),
                        json=self._payload(
                            messages,
                            temperature,
                            stream=False,
                            tools=tools,
                            tool_choice=tool_choice,
                        ),
                    )
                response.raise_for_status()
                return self._extract_message(response.json())
            except httpx.TimeoutException as exc:
                last_error = exc
                logger.warning("大模型调用超时（第 %s 次）", attempt + 1)
            except httpx.HTTPStatusError as exc:
                last_error = exc
                status_code = exc.response.status_code
                logger.warning("大模型返回异常状态码 %s（第 %s 次）", status_code, attempt + 1)
                # 鉴权类错误重试无意义
                if status_code in (401, 403):
                    raise AppException("大模型鉴权失败，请检查 MODEL_API_KEY 是否正确") from exc
                # 部分服务不支持 tools 字段，直接失败以便上层降级
                if status_code == 400 and tools:
                    raise AppException("当前模型不支持工具调用") from exc
            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning("大模型请求失败（第 %s 次）: %s", attempt + 1, exc)
            except (KeyError, IndexError, ValueError) as exc:
                last_error = exc
                logger.warning("大模型响应解析失败: %s", exc)

        raise AppException(f"大模型服务暂不可用: {last_error}")

    async def chat(self, messages: List[dict], temperature: Optional[float] = None) -> str:
        """非流式对话，返回完整回复文本。"""
        message = await self.chat_raw(messages, temperature=temperature)
        return (message.get("content") or "").strip()

    async def stream_chat(
        self,
        messages: List[dict],
        temperature: Optional[float] = None,
    ) -> AsyncIterator[str]:
        """流式对话，逐段产出增量文本。"""
        self._ensure_available()
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                async with client.stream(
                    "POST",
                    self._endpoint(),
                    headers=self._headers(),
                    json=self._payload(messages, temperature, stream=True),
                ) as response:
                    if response.status_code >= 400:
                        await response.aread()
                        raise AppException(
                            f"大模型流式接口异常（HTTP {response.status_code}）"
                        )
                    async for line in response.aiter_lines():
                        piece = self._parse_sse_line(line)
                        if piece:
                            yield piece
        except AppException:
            raise
        except httpx.TimeoutException as exc:
            raise AppException("大模型流式响应超时，请稍后重试") from exc
        except httpx.HTTPError as exc:
            logger.warning("大模型流式请求失败: %s", exc)
            raise AppException("大模型流式请求失败") from exc


_client: Optional[ModelClient] = None


def get_model_client() -> ModelClient:
    """返回模块级单例，便于复用连接配置。"""
    global _client
    if _client is None:
        _client = ModelClient()
    return _client
