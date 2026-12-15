"""知识库文档与切片的数据访问层。"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Select, delete, func, select
from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeChunk, KnowledgeDocument


class KnowledgeRepository:
    """知识库文档表与切片表的仓储。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _count(self, stmt: Select) -> int:
        """统计语句命中的总行数。"""
        total = self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
        return int(total or 0)

    # ---------- 文档 ----------
    def get_by_id(self, obj_id: int) -> Optional[KnowledgeDocument]:
        """按主键查询文档（统一签名）。"""
        return self.get_document(obj_id)

    def get_document(self, document_id: int) -> Optional[KnowledgeDocument]:
        """按主键查询知识文档。"""
        return self.db.get(KnowledgeDocument, document_id)

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        user_id: Optional[int] = None,
        **filters,
    ) -> tuple[list[KnowledgeDocument], int]:
        """分页查询文档（统一签名）。"""
        return self.list_documents(
            page=page, page_size=page_size, keyword=filters.get("keyword")
        )

    def list_documents(
        self, page: int = 1, page_size: int = 10, keyword: Optional[str] = None
    ) -> tuple[list[KnowledgeDocument], int]:
        """分页查询知识文档，支持标题/来源关键词过滤。"""
        stmt = select(KnowledgeDocument)
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(
                KnowledgeDocument.title.like(like) | KnowledgeDocument.source.like(like)
            )

        total = self._count(stmt)
        rows = self.db.scalars(
            stmt.order_by(KnowledgeDocument.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return list(rows), total

    def create(self, obj: KnowledgeDocument) -> KnowledgeDocument:
        """新增文档（统一签名）。"""
        return self.create_document(obj)

    def create_document(self, obj: KnowledgeDocument) -> KnowledgeDocument:
        """新增知识文档。"""
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: KnowledgeDocument, data: dict) -> KnowledgeDocument:
        """按字典更新文档字段。"""
        for key, value in data.items():
            setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: KnowledgeDocument) -> None:
        """删除文档（统一签名，先删切片）。"""
        self.delete_document(obj)

    def delete_document(self, obj: KnowledgeDocument) -> None:
        """删除知识文档，先清理其切片。"""
        self.delete_chunks_by_document(obj.id)
        self.db.delete(obj)
        self.db.commit()

    # ---------- 切片 ----------
    def count_chunks(self, document_id: int) -> int:
        """统计某文档的切片数量。"""
        total = self.db.scalar(
            select(func.count())
            .select_from(KnowledgeChunk)
            .where(KnowledgeChunk.document_id == document_id)
        )
        return int(total or 0)

    def list_chunks(self, document_id: Optional[int] = None) -> list[KnowledgeChunk]:
        """查询切片，document_id 为空时返回全部切片。"""
        stmt = select(KnowledgeChunk)
        if document_id is not None:
            stmt = stmt.where(KnowledgeChunk.document_id == document_id)
        stmt = stmt.order_by(KnowledgeChunk.document_id.asc(), KnowledgeChunk.chunk_index.asc())
        return list(self.db.scalars(stmt).all())

    def bulk_create_chunks(self, chunks: list[KnowledgeChunk]) -> list[KnowledgeChunk]:
        """批量写入切片。"""
        if not chunks:
            return []
        self.db.add_all(chunks)
        self.db.commit()
        return chunks

    def delete_chunks_by_document(self, document_id: int) -> None:
        """按文档删除全部切片。"""
        self.db.execute(
            delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document_id)
        )
        self.db.commit()

    def clear_all(self) -> None:
        """清空知识库（切片与文档全部删除）。"""
        self.db.execute(delete(KnowledgeChunk))
        self.db.execute(delete(KnowledgeDocument))
        self.db.commit()
