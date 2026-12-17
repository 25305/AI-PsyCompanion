"""Embedding 抽象(任务 3-07/3-08)。

- 默认:内置离线哈希向量(HashedEmbedding),零外部依赖、结果确定可复现
- 可选:OpenAI 兼容 Embedding 接口,在 .env 配置 EMBED_BASE_URL/EMBED_API_KEY/EMBED_MODEL 后自动切换
"""
import math
import re
import zlib
from typing import Protocol

import httpx
import jieba

from ..config import settings

DIM = 512


def tokenize(text: str) -> list[str]:
    """jiéba 分词 + 汉字 bigram(增强中文短语匹配)。"""
    words = [w.strip() for w in jieba.cut(text) if w.strip()]
    compact = re.sub(r"\s+", "", text)
    bigrams = [compact[i : i + 2] for i in range(len(compact) - 1)]
    return words + bigrams


def _hash_vec(tokens: list[str], dim: int = DIM) -> list[float]:
    """离线哈希向量:每个 token 对 dim 个独立哈希函数贡献 ±1,再 L2 归一化。

    相似文本拥有更多共同 token/bigram,因此余弦相似度更高。
    """
    vec = [0.0] * dim
    for tok in tokens:
        for i in range(dim):
            h = zlib.crc32(f"{i}:{tok}".encode("utf-8"))
            vec[i] += 1.0 if (h & 1) else -1.0
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


class EmbeddingProvider(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class HashedEmbedding:
    """内置离线向量(默认方案,无需 API Key)。"""

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [_hash_vec(tokenize(t)) for t in texts]


class OpenAICompatEmbedding:
    """OpenAI 兼容 Embedding 接口(POST {base_url}/embeddings)。"""

    def __init__(self, base_url: str, api_key: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    def embed(self, texts: list[str]) -> list[list[float]]:
        with httpx.Client(timeout=30) as client:
            resp = client.post(
                f"{self.base_url}/embeddings",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "input": texts},
            )
            resp.raise_for_status()
            data = resp.json()["data"]
            data.sort(key=lambda x: x["index"])
            vecs = [item["embedding"] for item in data]
        # 归一化,保证余弦计算一致
        return [[x / (math.sqrt(sum(v * v for v in vec)) or 1.0) for x in vec] for vec in vecs]


def get_embedder() -> EmbeddingProvider:
    if settings.embed_base_url and settings.embed_api_key and settings.embed_model:
        return OpenAICompatEmbedding(settings.embed_base_url, settings.embed_api_key, settings.embed_model)
    return HashedEmbedding()
