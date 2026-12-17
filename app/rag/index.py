"""内存检索索引(任务 3-08):向量检索与关键词检索的混合排序。

- 向量侧:离线模式使用 IDF 加权哈希向量(词 + 汉字 bigram + 标题加权),
  稀有词主导余弦方向,常用词被抑制;配置 OpenAI 兼容 Embedding 后改用库内存储向量
- 关键词侧:BM25(jiéba 分词)
- 混合打分:s = w_bm25 * BM25归一化分 + w_vec * 余弦相似度(权重可配置)
- TopK 与相似度阈值过滤;返回固定字段 title、content、score、source;
  无命中时返回兜底提示而不编造内容
"""
import math
import threading
from dataclasses import dataclass

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from ..config import settings
from ..models import KnowledgeChunk, KnowledgeDoc
from .bm25 import BM25, tokenize as bm25_tokenize
from .embeddings import char_bigrams, get_embedder, hash_vec_weighted, tokenize_words

FALLBACK_TIP = (
    "抱歉,知识库中暂时没有找到与您的问题直接相关的专业内容,我不会编造专业建议。"
    "建议您:1) 换一种说法重新描述问题;2) 如需专业帮助,请联系学校心理健康教育与咨询中心预约面谈。"
)

TITLE_WEIGHT = 5.0  # 标题词在向量中的加权倍数
TITLE_FIELD_BOOST = 2.0  # 标题字段在 BM25 中的加权倍数


@dataclass
class ChunkEntry:
    id: int
    doc_id: int
    title: str
    source: str
    content: str
    embedding: list[float] | None


def compute_idf(token_lists: list[list[str]]) -> dict[str, float]:
    """语料 IDF:log(1 + (N - df + 0.5) / (df + 0.5))。"""
    n = max(1, len(token_lists))
    df: dict[str, int] = {}
    for tokens in token_lists:
        for t in set(tokens):
            df[t] = df.get(t, 0) + 1
    return {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}


class KnowledgeIndex:
    """全量切片的内存索引。写入后调用 reload() 热更新,检索不中断。"""

    def __init__(self):
        self._lock = threading.Lock()
        self._entries: list[ChunkEntry] = []
        self._bm25: BM25 | None = None
        self._bm25_title: BM25 | None = None  # 标题独立字段
        self._matrix: np.ndarray | None = None
        self._idf: dict[str, float] = {}
        self._use_stored_embeddings = False
        self._version = 0

    @property
    def _use_api_embeddings(self) -> bool:
        return bool(settings.embed_base_url and settings.embed_api_key and settings.embed_model)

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

        # 双字段 BM25:正文为主字段,标题独立成字段(命中标题的词权重更高)
        bm25 = BM25([bm25_tokenize(e.title + " " + e.content) for e in entries]) if entries else None
        bm25_title = BM25([bm25_tokenize(e.title) for e in entries]) if entries else None

        matrix = None
        idf: dict[str, float] = {}
        use_stored = self._use_api_embeddings
        if entries:
            if use_stored:
                vecs = [e.embedding for e in entries]
                if vecs and vecs[0] is not None:
                    m = np.array(vecs, dtype=float)
                    matrix = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
            else:
                # IDF 加权哈希向量:词(权重1)+ bigram(权重1)+ 标题词(权重 TITLE_WEIGHT)
                doc_token_lists = []
                weighted_lists = []
                for e in entries:
                    words = tokenize_words(e.content)
                    bigrams = char_bigrams(e.content)
                    title_words = tokenize_words(e.title)
                    doc_token_lists.append(words + bigrams)
                    weighted_lists.append(
                        [(t, 1.0) for t in words]
                        + [(t, 1.0) for t in bigrams]
                        + [(t, TITLE_WEIGHT) for t in title_words]
                    )
                idf = compute_idf(doc_token_lists)
                m = np.zeros((len(entries), 512))
                for i, wl in enumerate(weighted_lists):
                    v = hash_vec_weighted([(t, w * idf.get(t, 1.0)) for t, w in wl])
                    m[i] = v
                matrix = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)

        with self._lock:
            self._entries = entries
            self._bm25 = bm25
            self._bm25_title = bm25_title
            self._matrix = matrix
            self._idf = idf
            self._use_stored_embeddings = use_stored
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
        """混合检索,返回 (results, fallback)。"""
        top_k = top_k or settings.search_top_k
        threshold = threshold if threshold is not None else settings.search_threshold
        w_bm25 = settings.search_bm25_weight
        w_vec = settings.search_vector_weight

        with self._lock:
            entries = self._entries
            bm25 = self._bm25
            bm25_title = self._bm25_title
            matrix = self._matrix
            idf = self._idf
            use_stored = self._use_stored_embeddings

        if not entries:
            return [], True

        # ---- BM25 打分(正文 + 加权标题字段)----
        query_tokens = bm25_tokenize(query)
        bm25_scores = np.zeros(len(entries))
        if bm25 is not None:
            for i, e in enumerate(entries):
                bm25_scores[i] = bm25.score(query_tokens, bm25_tokenize(e.title + " " + e.content))
                # 标题字段加权:标题命中的词贡献更高(标题是主题的最强标记)
                if bm25_title is not None:
                    bm25_scores[i] += TITLE_FIELD_BOOST * bm25_title.score(
                        query_tokens, bm25_tokenize(e.title)
                    )

        # ---- 余弦相似度 ----
        if matrix is not None:
            if use_stored:
                qvec = np.array(get_embedder().embed([query])[0], dtype=float)
            else:
                words = tokenize_words(query)
                bigrams = char_bigrams(query)
                oov_idf = math.log(1 + (len(entries) + 0.5) / 0.5)  # 未见词取较高 IDF
                qvec = np.array(
                    hash_vec_weighted([(t, idf.get(t, oov_idf)) for t in words + bigrams]),
                    dtype=float,
                )
            qnorm = np.linalg.norm(qvec) or 1.0
            cos = matrix @ (qvec / qnorm)
        else:
            cos = np.zeros(len(entries))

        # 饱和归一化:弱关键词匹配(单罕见词)得分低,避免无关提问"漏出"结果;
        # 强匹配渐近 1.0,与余弦得分可比
        bm25_norm = bm25_scores / (bm25_scores + 3.0)
        final = w_bm25 * bm25_norm + w_vec * cos

        order = np.argsort(-final)
        results = []
        for i in order[:top_k]:
            score = float(final[i])
            if score < threshold:
                break  # order 为降序,后续分数更低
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
