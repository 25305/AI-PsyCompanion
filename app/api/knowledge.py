"""知识库接口(任务 3-08/3-09):检索、上传、解析状态查询、删除与重建索引。

- 管理接口(上传/删除/重建)仅管理员可用
- 检索接口 /knowledge/search 供 Agent 与前端引用卡片共用
"""
from fastapi import APIRouter, Depends, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from ..config import settings
from ..core.deps import PageQuery, get_current_user, page_params, require_admin
from ..core.errors import bad_request, file_too_large, not_found
from ..database import get_db
from ..models import KnowledgeDoc, User
from ..rag.index import FALLBACK_TIP, knowledge_index
from ..schemas.common import dt_str, ok, page_data
from ..services.knowledge import parse_uploaded_file, ingest_doc, rebuild_all

router = APIRouter(prefix="/knowledge", tags=["知识库"])


class SearchQuery(BaseModel):
    q: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=settings.search_top_k, ge=1, le=20)
    threshold: float = Field(default=settings.search_threshold, ge=0.0, le=1.0)


def doc_out(d: KnowledgeDoc) -> dict:
    return {
        "id": d.id,
        "title": d.title,
        "source": d.source,
        "category": d.category,
        "status": d.status,  # 解析状态:pending/ready/failed
        "error_msg": d.error_msg,
        "chunk_count": d.chunk_count,
        "file_name": d.file_name,
        "file_size": d.file_size,
        "created_at": dt_str(d.created_at),
        "updated_at": dt_str(d.updated_at),
    }


@router.get("/search", summary="混合检索(向量 + 关键词)")
def search_knowledge(
    q: str = Query(min_length=1, max_length=500, description="检索问题"),
    top_k: int = Query(default=settings.search_top_k, ge=1, le=20),
    threshold: float = Query(default=settings.search_threshold, ge=0.0, le=1.0),
    user: User = Depends(get_current_user),
):
    results, fallback = knowledge_index.search(q, top_k, threshold)
    return ok(
        {
            "query": q,
            "total": len(results),
            "results": results,
            "fallback": fallback,
            "fallback_tip": FALLBACK_TIP if fallback else None,
        },
        "success",
    )


@router.post("/docs", summary="上传知识文档(管理员)")
async def upload_doc(
    file: UploadFile,
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    data = await file.read()
    max_bytes = settings.upload_max_size_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise file_too_large(settings.upload_max_size_mb)
    if not file.filename:
        raise bad_request("缺少文件名")
    content = parse_uploaded_file(file.filename, data)
    if not content.strip():
        raise bad_request("文件内容为空")
    title = file.filename.rsplit(".", 1)[0][:200]
    doc = KnowledgeDoc(
        title=title,
        source="用户上传",
        category="用户上传",
        content=content,
        status="pending",
        file_name=file.filename[:255],
        file_size=len(data),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    ingest_doc(doc, db, commit=True)
    db.refresh(doc)
    return ok(doc_out(doc), "上传并入库成功")


@router.get("/docs", summary="知识文档列表(管理员)")
def list_docs(
    status: str | None = Query(default=None, description="pending/ready/failed"),
    query: PageQuery = Depends(page_params),
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    stmt = select(KnowledgeDoc)
    if status is not None:
        stmt = stmt.where(KnowledgeDoc.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(KnowledgeDoc.created_at.desc(), KnowledgeDoc.id.desc()).offset(query.offset).limit(query.page_size)
    ).all()
    return ok(page_data(total or 0, [doc_out(d) for d in rows], query.page, query.page_size))


@router.get("/docs/{doc_id}", summary="文档详情与解析状态查询(管理员)")
def get_doc(
    doc_id: int,
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    d = db.get(KnowledgeDoc, doc_id)
    if d is None:
        raise not_found("知识文档不存在")
    return ok(doc_out(d))


@router.delete("/docs/{doc_id}", summary="删除知识文档(管理员)")
def delete_doc(
    doc_id: int,
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    d = db.get(KnowledgeDoc, doc_id)
    if d is None:
        raise not_found("知识文档不存在")
    db.delete(d)
    db.commit()
    knowledge_index.reload(db)
    return ok(message="删除成功")


@router.post("/docs/{doc_id}/rebuild", summary="重建单篇文档索引(管理员)")
def rebuild_doc(
    doc_id: int,
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    d = db.get(KnowledgeDoc, doc_id)
    if d is None:
        raise not_found("知识文档不存在")
    ingest_doc(d, db, commit=True)
    db.refresh(d)
    return ok(doc_out(d), "重建完成" if d.status == "ready" else "重建失败")


@router.post("/rebuild", summary="重建全部知识库索引(管理员)")
def rebuild_knowledge(
    admin: User = Depends(require_admin),
    db: DbSession = Depends(get_db),
):
    stats = rebuild_all(db)
    return ok(stats, "全量重建完成")
