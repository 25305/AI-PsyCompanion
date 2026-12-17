"""知识库入库与管理服务(任务 3-07 ~ 3-09)。

- 清洗、切分(500-800 字、重叠 80 字)、向量化与入库
- 重建索引:单文档事务内"先建新切片、再删旧切片",重建过程不影响线上检索
"""
import io
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session as DbSession

from ..core.errors import unsupported_type
from ..models import KnowledgeChunk, KnowledgeDoc
from ..rag.chunker import split_text
from ..rag.embeddings import get_embedder
from ..rag.index import knowledge_index

ALLOWED_EXTS = {".txt", ".md", ".docx"}


def parse_uploaded_file(filename: str, data: bytes) -> str:
    """按扩展名解析上传文件,返回纯文本。"""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise unsupported_type("仅支持 .txt、.md、.docx 格式")
    if ext == ".docx":
        import docx

        doc = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    # txt/md:优先 utf-8,失败回退 gbk
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("gbk", errors="replace")


def ingest_doc(doc: KnowledgeDoc, db: DbSession, commit: bool = True) -> None:
    """对单篇文档执行:切分 → 向量化 → 事务内替换切片 → 刷新内存索引。"""
    try:
        texts = split_text(doc.content)
        if not texts:
            doc.status = "failed"
            doc.error_msg = "文档内容为空,无法切分"
            db.commit()
            return
        embeddings = get_embedder().embed(texts)
        db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.doc_id == doc.id))
        db.add_all(
            KnowledgeChunk(
                doc_id=doc.id,
                chunk_index=i,
                content=t,
                embedding=e,
                char_count=len(t),
            )
            for i, (t, e) in enumerate(zip(texts, embeddings))
        )
        doc.chunk_count = len(texts)
        doc.status = "ready"
        doc.error_msg = ""
        if commit:
            db.commit()
    except Exception as exc:  # 单篇失败不影响其他文档
        db.rollback()
        doc.status = "failed"
        doc.error_msg = f"入库失败: {type(exc).__name__}: {exc}"[:500]
        if commit:
            db.commit()
    finally:
        # 重建完成后刷新内存索引(写入期间线上检索仍用旧索引)
        knowledge_index.reload(db)


def rebuild_all(db: DbSession) -> dict:
    """重建全部文档索引,返回统计结果。"""
    docs = db.scalars(select(KnowledgeDoc)).all()
    ok_count = fail_count = 0
    for doc in docs:
        # 从库内全文重新切分,保证可重复执行
        ingest_doc(doc, db, commit=True)
        db.refresh(doc)
        if doc.status == "ready":
            ok_count += 1
        else:
            fail_count += 1
    knowledge_index.reload(db)
    return {"total": len(docs), "ready": ok_count, "failed": fail_count}
