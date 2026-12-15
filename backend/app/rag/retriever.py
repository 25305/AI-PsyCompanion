"""检索器：向量余弦相似度 + 关键词匹配的混合排序（纯 Python 实现）。"""

import math
import re
from typing import Dict, List, Set

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.rag.embeddings import get_embedding_client
from app.rag.vector_store import VectorStore

logger = get_logger("app.rag.retriever")

# 混合排序权重：向量分 + 关键词分
VECTOR_WEIGHT = 0.7
KEYWORD_WEIGHT = 0.3

_EN_WORD_RE = re.compile(r"[a-z0-9]+")
_CN_SEGMENT_RE = re.compile(r"[\u4e00-\u9fff]+")


def cosine_similarity(left: List[float], right: List[float]) -> float:
    """纯 Python 余弦相似度。"""
    if not left or not right:
        return 0.0
    size = min(len(left), len(right))
    dot = 0.0
    left_norm = 0.0
    right_norm = 0.0
    for index in range(size):
        a = left[index]
        b = right[index]
        dot += a * b
        left_norm += a * a
        right_norm += b * b
    if left_norm <= 0 or right_norm <= 0:
        return 0.0
    return dot / (math.sqrt(left_norm) * math.sqrt(right_norm))


def tokenize(text: str) -> List[str]:
    """分词：英文按单词，中文按 2-gram。"""
    content = (text or "").lower()
    tokens: List[str] = []

    for word in _EN_WORD_RE.findall(content):
        if len(word) > 1:
            tokens.append(word)

    for segment in _CN_SEGMENT_RE.findall(content):
        if len(segment) == 1:
            tokens.append(segment)
            continue
        for index in range(len(segment) - 1):
            tokens.append(segment[index : index + 2])

    return tokens


class Retriever:
    """知识库检索。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.vector_store = VectorStore(db)

    async def search(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.2,
    ) -> List[dict]:
        """混合检索，返回 [{title, content, score, source, ...}]；无命中返回 []。"""
        text = (query or "").strip()
        if not text:
            return []

        chunks = self.vector_store.load_all()
        if not chunks:
            logger.info("知识库暂无切片，检索返回空结果")
            return []

        # 向量化查询：未配置或调用失败时降级为纯关键词检索
        query_vector: List[float] = []
        client = get_embedding_client()
        if client.available:
            try:
                query_vector = await client.embed_one(text)
            except Exception as exc:
                logger.warning("查询向量化失败，降级为关键词检索: %s", exc)

        query_tokens: Set[str] = set(tokenize(text))
        scored: List[dict] = []
        for chunk in chunks:
            content = chunk.get("content") or ""
            vector_score = (
                cosine_similarity(query_vector, chunk.get("embedding") or [])
                if query_vector
                else 0.0
            )
            keyword_score = self._keyword_score(query_tokens, content)
            if query_vector:
                score = VECTOR_WEIGHT * vector_score + KEYWORD_WEIGHT * keyword_score
            else:
                score = keyword_score

            if score < threshold:
                continue
            scored.append(
                {
                    "chunk_id": chunk.get("chunk_id"),
                    "document_id": chunk.get("document_id"),
                    "title": chunk.get("title") or "",
                    "content": content,
                    "score": round(score, 4),
                    "source": chunk.get("title") or "知识库",
                }
            )

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[: max(1, int(top_k))]

    @staticmethod
    def _keyword_score(query_tokens: Set[str], content: str) -> float:
        """关键词覆盖率。"""
        if not query_tokens:
            return 0.0
        content_tokens: Set[str] = set(tokenize(content))
        if not content_tokens:
            return 0.0
        return len(query_tokens & content_tokens) / len(query_tokens)

    def score_map(self, query: str, contents: List[str]) -> Dict[int, float]:
        """离线调试用：计算查询与一批文本的关键词得分。"""
        tokens = set(tokenize(query))
        return {
            index: self._keyword_score(tokens, content)
            for index, content in enumerate(contents or [])
        }
