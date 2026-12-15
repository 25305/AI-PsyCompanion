"""向量存储：切片与向量统一落在 MySQL 普通表（embedding_json 字段），
不依赖 MySQL VECTOR 类型，便于在 SQLite 等环境跑测试。
"""

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models import KnowledgeChunk, KnowledgeDocument
from app.repositories.knowledge_repository import KnowledgeRepository

logger = get_logger("app.rag.vector_store")


class VectorStore:
    """切片的写入与读取。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = KnowledgeRepository(db)

    def save_chunks(self, document_id: int, chunks_with_vectors: List[dict]) -> int:
        """批量写入切片与向量，返回写入条数。"""
        objects: List[KnowledgeChunk] = []
        for item in chunks_with_vectors or []:
            content = (item.get("content") or "").strip()
            if not content:
                continue
            objects.append(
                KnowledgeChunk(
                    document_id=int(document_id),
                    chunk_index=int(item.get("chunk_index") or 0),
                    content=content,
                    embedding_json=json.dumps(item.get("embedding") or [], ensure_ascii=False),
                )
            )

        if not objects:
            return 0

        self.repo.bulk_create_chunks(objects)
        logger.info("文档 %s 写入切片 %s 条", document_id, len(objects))
        return len(objects)

    def delete_by_document(self, document_id: int) -> None:
        """删除指定文档的全部切片。"""
        self.repo.delete_chunks_by_document(document_id)

    def load_all(self) -> List[dict]:
        """加载全部切片（含解析后的向量与所属文档标题）。"""
        try:
            chunks = self.repo.list_chunks(None)
        except Exception as exc:
            logger.warning("读取知识切片失败: %s", exc)
            return []

        title_map = self._document_titles()
        rows: List[dict] = []
        for chunk in chunks or []:
            document_id = getattr(chunk, "document_id", None)
            rows.append(
                {
                    "chunk_id": getattr(chunk, "id", None),
                    "document_id": document_id,
                    "title": title_map.get(document_id, ""),
                    "content": getattr(chunk, "content", "") or "",
                    "embedding": self._parse_embedding(getattr(chunk, "embedding_json", None)),
                }
            )
        return rows

    def get_embedding(self, chunk_id: int) -> List[float]:
        """查询单条切片的向量。"""
        chunk = self.db.get(KnowledgeChunk, int(chunk_id))
        if chunk is None:
            return []
        return self._parse_embedding(getattr(chunk, "embedding_json", None))

    # ---------- 内部工具 ----------
    def _document_titles(self) -> Dict[int, str]:
        """构建 “文档 ID -> 标题” 映射。"""
        try:
            rows = self.db.scalars(select(KnowledgeDocument)).all()
        except Exception as exc:
            logger.warning("读取知识文档标题失败: %s", exc)
            return {}
        return {getattr(row, "id", None): getattr(row, "title", "") for row in rows}

    @staticmethod
    def _parse_embedding(raw: Optional[str]) -> List[float]:
        """把 embedding_json 解析为浮点数组。"""
        if not raw:
            return []
        try:
            data = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            return []
        if not isinstance(data, list):
            return []
        try:
            return [float(value) for value in data]
        except (TypeError, ValueError):
            return []
