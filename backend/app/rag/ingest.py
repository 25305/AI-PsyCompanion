"""知识库导入流水线：读取 → 清洗 → 切分 → 向量化 → 入库。

重复导入按 ``source`` 去重：同一来源的文档会覆盖原文档并重建切片。
文档正文只存在于切片中（knowledge_documents 表不存正文）。
"""

from typing import Dict, List, Optional

from sqlalchemy import select

from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models import KnowledgeDocument
from app.rag.cleaner import clean_documents, clean_text
from app.rag.embeddings import get_embedding_client
from app.rag.loader import Document, load_documents, load_file
from app.rag.splitter import TextSplitter
from app.rag.vector_store import VectorStore

logger = get_logger("app.rag.ingest")


async def _embed_texts(texts: List[str]) -> List[List[float]]:
    """向量化一批文本；未配置或失败时返回空向量，保证关键词检索仍可用。"""
    if not texts:
        return []

    client = get_embedding_client()
    if not client.available:
        logger.warning("向量模型未配置，切片以空向量入库（仅关键词可检索）")
        return [[] for _ in texts]

    try:
        vectors = await client.embed(texts)
    except Exception as exc:
        logger.warning("向量化失败，切片以空向量入库: %s", exc)
        return [[] for _ in texts]

    if len(vectors) != len(texts):
        logger.warning("向量条数与切片数不一致，按空向量处理: %s != %s", len(vectors), len(texts))
        return [[] for _ in texts]
    return vectors


async def _vectorize(db, store: VectorStore, document, title: str, content: str) -> int:
    """切分 + 向量化 + 写入切片。"""
    splitter = TextSplitter()
    chunks = splitter.split(content, title=title)
    if not chunks:
        return 0

    vectors = await _embed_texts([item["content"] for item in chunks])
    payload = [{**chunk, "embedding": vector} for chunk, vector in zip(chunks, vectors)]
    return store.save_chunks(getattr(document, "id"), payload)


async def _save_document(db, store: VectorStore, document: Document) -> int:
    """按 source 去重后写入单个文档，返回切片数。"""
    content = clean_text(document.content)
    if not content:
        return 0

    existing = (
        db.execute(
            select(KnowledgeDocument).where(KnowledgeDocument.source == document.source)
        )
        .scalars()
        .first()
    )

    if existing is not None:
        # 重复导入：清空旧切片后覆盖标题
        store.delete_by_document(getattr(existing, "id"))
        existing.title = document.title
        existing.status = "processing"
        db.commit()
        record = existing
    else:
        record = KnowledgeDocument(
            title=document.title,
            source=document.source,
            category="general",
            status="processing",
        )
        db.add(record)
        db.commit()

    count = await _vectorize(db, store, record, document.title, content)
    if count:
        record.status = "ready"
        try:
            db.commit()
        except Exception:  # 状态更新失败不影响切片
            db.rollback()
    return count


async def ingest_documents(raw_dir: Optional[str] = None) -> Dict[str, int]:
    """导入目录下全部文档，返回统计信息。"""
    summary = {"documents": 0, "chunks": 0, "skipped": 0, "errors": 0}
    documents = load_documents(raw_dir)
    if not documents:
        logger.info("未发现可导入的文档")
        return summary

    cleaned = clean_documents(documents)
    summary["skipped"] = len(documents) - len(cleaned)

    db = SessionLocal()
    try:
        store = VectorStore(db)
        for document in cleaned:
            try:
                count = await _save_document(db, store, document)
                if count == 0:
                    summary["skipped"] += 1
                    continue
                summary["documents"] += 1
                summary["chunks"] += count
            except Exception as exc:
                db.rollback()
                logger.exception("文档导入失败 %s: %s", document.source, exc)
                summary["errors"] += 1
    finally:
        db.close()

    logger.info("知识库导入完成: %s", summary)
    return summary


async def ingest_file(path: str) -> Dict[str, int]:
    """导入单个文件（供上传后即时入库使用）。"""
    summary = {"documents": 0, "chunks": 0, "skipped": 0, "errors": 0}
    document = load_file(path)
    if document is None:
        summary["skipped"] = 1
        return summary

    db = SessionLocal()
    try:
        count = await _save_document(db, VectorStore(db), document)
        if count:
            summary["documents"] = 1
            summary["chunks"] = count
        else:
            summary["skipped"] = 1
    except Exception as exc:
        db.rollback()
        logger.exception("文件导入失败 %s: %s", path, exc)
        summary["errors"] = 1
    finally:
        db.close()
    return summary


async def ingest_document(
    document_id: int,
    title: str,
    content: str,
    source: Optional[str] = None,
) -> Dict[str, int]:
    """为已存在的知识文档补充切片（管理端新建文档时调用）。"""
    db = SessionLocal()
    try:
        document = db.get(KnowledgeDocument, int(document_id))
        if document is None:
            raise NotFoundError("知识文档不存在")

        cleaned = clean_text(content or "")
        if not cleaned:
            return {"document_id": document_id, "chunks": 0, "skipped": 1, "errors": 0}

        if source and not getattr(document, "source", None):
            document.source = source
            db.commit()

        store = VectorStore(db)
        # 重复导入同一文档时先清理旧切片
        store.delete_by_document(int(document_id))
        count = await _vectorize(
            db, store, document, title or getattr(document, "title", ""), cleaned
        )
        if count:
            document.status = "ready"
            try:
                db.commit()
            except Exception:
                db.rollback()
        return {"document_id": document_id, "chunks": count, "skipped": 0, "errors": 0}
    finally:
        db.close()
