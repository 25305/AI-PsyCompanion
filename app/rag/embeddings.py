"""Embedding 抽象(任务 3-07/3-08)。

- 默认:内置离线哈希向量,零外部依赖、结果确定可复现
- 可选:OpenAI 兼容 Embedding 接口,在 .env 配置 EMBED_BASE_URL/EMBED_API_KEY/EMBED_MODEL 后自动切换
- 检索索引使用 IDF 加权哈希向量(index.py),入库存储使用本模块的文档级向量
"""
import hashlib
import math
import re
from typing import Protocol

import httpx
import jieba
import numpy as np

from ..config import settings

DIM = 512

_CJK = re.compile(r"[\u4e00-\u9fff]")
_TOKEN_RE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]+")

# token → ±1 符号模式缓存(blake2b 摘要 512 bit,雪崩特性保证各维度独立)
_SIGN_CACHE: dict[str, np.ndarray] = {}


def tokenize_words(text: str) -> list[str]:
    """jiéba 分词,过滤标点、空白与纯符号 token(保留汉字/字母/数字)。"""
    out: list[str] = []
    for w in jieba.cut(text):
        w = w.strip()
        if not w:
            continue
        if _CJK.search(w) or w.isalnum():
            out.append(w)
    return out


def char_bigrams(text: str) -> list[str]:
    """连续汉字/字母的字符 bigram,增强中文短语匹配。"""
    compact = re.sub(r"[\s\u3000]+", "", text)
    return [compact[i : i + 2] for i in range(len(compact) - 1)]


def _sign_pattern(tok: str) -> np.ndarray:
    """token 的 ±1 符号模式:blake2b 摘要 512 bit,各维度互相独立。"""
    pat = _SIGN_CACHE.get(tok)
    if pat is None:
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=64).digest()  # 512 bit
        bits = np.unpackbits(np.frombuffer(digest, dtype=np.uint8))  # MSB 优先
        pat = (bits.astype(np.float64) * 2.0 - 1.0).copy()  # 0→-1, 1→+1
        _SIGN_CACHE[tok] = pat
    return pat


def hash_vec_weighted(pairs: list[tuple[str, float]], dim: int = DIM) -> list[float]:
    """加权哈希向量:每个 (token, weight) 叠加其 ±1 符号模式,再 L2 归一化。

    相似文本共享更多 token,因此余弦相似度更高;不同维度来自哈希摘要的
    独立 bit,保证向量不塌缩(对比:crc32 逐位奇偶性存在结构导致共线)。
    """
    if dim > DIM:
        raise ValueError(f"dim 不能超过 {DIM}")
    if not pairs:
        return [0.0] * dim
    vec = np.zeros(dim)
    for tok, w in pairs:
        if w:
            vec += w * _sign_pattern(tok)[:dim]
    norm = float(np.linalg.norm(vec)) or 1.0
    return (vec / norm).tolist()


class EmbeddingProvider(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class HashedEmbedding:
    """内置离线向量(默认方案,无需 API Key):词 + bigram 的等权哈希向量。"""

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            pairs = [(tok, 1.0) for tok in tokenize_words(t) + char_bigrams(t)]
            out.append(hash_vec_weighted(pairs))
        return out


class OpenAICompatEmbedding:
    """OpenAI 兼容 Embedding 接口(POST {base_url}/embeddings)。"""

    def __init__(self, base_url: str, api_key: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    def embed(self, texts: list[str]) -> list[list[float]]:
        with httpx.Client(timeout=60) as client:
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
