"""Embedding 客户端：调用 OpenAI 兼容的 ``/embeddings`` 接口。"""

from typing import List, Optional

import httpx

from app.core.config import settings
from app.core.exceptions import AppException, ModelNotConfiguredError
from app.core.logging import get_logger

logger = get_logger("app.rag.embeddings")


class EmbeddingClient:
    """向量化客户端。"""

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        self.base_url = (base_url or settings.EMBEDDING_BASE_URL or "").rstrip("/")
        # Embedding 允许复用大模型密钥（settings.embedding_configured 已做兼容）
        self.api_key = (
            settings.EMBEDDING_API_KEY or settings.MODEL_API_KEY
            if api_key is None
            else api_key
        )
        self.model = model or settings.EMBEDDING_MODEL
        self.timeout_seconds = settings.MODEL_TIMEOUT_SECONDS

    @property
    def available(self) -> bool:
        """是否已配置可用的服务地址与密钥。"""
        return bool(self.base_url and self.api_key)

    def _ensure_available(self) -> None:
        if not self.available:
            raise ModelNotConfiguredError(
                "向量模型未配置，请先在 .env 中填写 EMBEDDING_API_KEY（或复用 MODEL_API_KEY）"
            )

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """批量向量化。"""
        self._ensure_available()
        payload_texts = [text if text and text.strip() else "空" for text in texts or []]
        if not payload_texts:
            return []

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    f"{self.base_url}/embeddings",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={"model": self.model, "input": payload_texts},
                )
            response.raise_for_status()
            data = response.json()
        except httpx.TimeoutException as exc:
            raise AppException("向量化请求超时，请稍后重试") from exc
        except httpx.HTTPStatusError as exc:
            logger.warning("向量化接口返回异常状态码: %s", exc.response.status_code)
            raise AppException("向量化服务返回异常，请检查 EMBEDDING_* 配置") from exc
        except httpx.HTTPError as exc:
            raise AppException(f"向量化请求失败: {exc}") from exc
        except ValueError as exc:
            raise AppException("向量化响应解析失败") from exc

        items = (data or {}).get("data") or []
        if not items:
            raise AppException("向量化服务返回结果为空")

        # 按 index 排序，保证与入参顺序一致
        items = sorted(items, key=lambda item: item.get("index", 0))
        vectors = [list(item.get("embedding") or []) for item in items]
        if len(vectors) != len(payload_texts):
            logger.warning("向量化返回条数与入参不一致: %s != %s", len(vectors), len(payload_texts))
        return vectors

    async def embed_one(self, text: str) -> List[float]:
        """单条文本向量化。"""
        vectors = await self.embed([text])
        return vectors[0] if vectors else []


_embedding_client: Optional[EmbeddingClient] = None


def get_embedding_client() -> EmbeddingClient:
    """返回模块级单例。"""
    global _embedding_client
    if _embedding_client is None:
        _embedding_client = EmbeddingClient()
    return _embedding_client
