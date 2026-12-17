"""内存检索索引(任务 3-08):向量检索与关键词检索的混合排序。

- 混合打分:s = w_bm25 * BM25归一化分 + w_vec * 余弦相似度(权重可配置)
- TopK 与相似度阈值过滤
- 返回 title、content、score、source;无命中时返回兜底提示而不编造内容
"""
import threading
from dataclasses import dataclass

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from ..config import settings
from ..models import KnowledgeChunk, KnowledgeDoc
from .bm25 import BM25, tokenize
from .embeddings import get_embedder

FALLBACK_TIP = (
    "抱歉,知识库中暂时没有找到与您的问题直接相关的专业内容,我不会编造专业建议。"
    "建议您:1) 换一种说法重新描述问题;2) 如需专业帮助,请联系学校心理健康教育与咨询中心预约面谈。"
)


@dataclass
class ChunkEntry:
    id: int
    doc_id: int
    title: str
    source: str
    content: str
    embedding: list[float] | None


class KnowledgeIndex:
    """全量切片的内存索引。写入后调用 reload() 即可热更新,检索不中断。"""

    def __init__(self):
        self._lock = threading.Lock()
        self._entries: list[ChunkEntry] = []
        self._bm25: BM25 | None = None
        self._matrix: np.ndarray | None = None
        self._version = 0

    def reload(self, db: DbSession) -> int:
        """从数据库全量加载切片并重建 BM25 与向量矩阵。"""
        rows = db.execute(
            select(KnowledgeChunk, KnowledgeDoc.title, KnowledgeDoc.source)
            .join(KnowledgeDoc, KnowledgeDoc.id == KnowledgeChunk.doc_id)
            .where(KnowledgeDoc.status == "ready")
        ).all()
        entries = [
            ChunkEntry(
                id=chunk.id,
                doc_id=chunk.doc_id,
                title=doc_title,
                source=doc_source,
                content=chunk.content,
                embedding=list(chunk.embedding) if chunk.embedding else None,
            )
            for chunk, doc_title, doc_source in rows
        ]
        bm25 = BM25([tokenize(e.content) for e in entries]) if entries else None
        matrix = None
        if entries:
            vecs = [e.embedding for e in entries]
            if vecs and vecs[0] is not None:
                m = np.array(vecs, dtype=float)
                norms = np.linalg.norm(m, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                matrix = m / norms
        with self._lock:
            self._entries = entries
            self._bm25 = bm25
            self._matrix = matrix
            self._version += 1
        return len(entries)

    @property
    def chunk_count(self) -> int:
        with self._lock:
            return len(self._entries)

    def search(
        self,
        query: str,
        top_k: int | None = None,
        threshold: float | None = None,
    ) -> tuple[list[dict], bool]:
        """混合检索。

        返回 (results, fallback)。results 元素含固定字段 title/content/score/source
        (任务书约定),另附 doc_id/chunk_id 便于引用。
        """
        top_k = top_k or settings.search_top_k
        threshold = threshold if threshold is not None else settings.search_threshold
        w_bm25 = settings.search_bm25_weight
        w_vec = settings.search_vector_weight

        with self._lock:
            entries = self._entries
            bm25 = self._bm25
            matrix = self._matrix

        if not entries:
            return [], True

        query_tokens = tokenize(query)
        qvec = np.array(get_embedder().embed([query])[0], dtype=float)
        qnorm = np.linalg.norm(qvec) or 1.0
        qvec = qvec / qnorm

        # BM25 打分(相对语料库)
        bm25_scores = np.zeros(len(entries))
        if bm25 is not None:
            # 文档分词缓存,避免重复分词
            doc_tokens = [tokenize(e.content) for e in entries]
            for i, dt in enumerate(doc_tokens):
                bm25_scores[i] = bm25.score(query_tokens, dt)

        # 余弦相似度
        if matrix is not None:
            cos = matrix @ qvec
        else:
            cos = np.zeros(len(entries))

        max_bm25 = float(bm25_scores.max()) if len(bm25_scores) else 1.0
        if max_bm25 > 0:
            bm25_norm = bm25_scores / max_bm25
        else:
            bm25_norm = bm25_scores
        final = w_bm25 * bm25_norm + w_vec * cos

        order = np.argsort(-final)
        results = []
        for i in order[:top_k]:
            score = float(final[i])
            if score < threshold:
                break  # order 降序,后续更小
            e = entries[i]
            results.append(
                {
                    "title": e.title,
                    "content": e.content,
                    "score": round(score, 4),
                    "source": e.source,
                    "doc_id": e.doc_id,
                    "chunk_id": e.id,
                }
            )
        return results, len(results) == 0


# 全局单例
knowledge_index = KnowledgeIndex()
