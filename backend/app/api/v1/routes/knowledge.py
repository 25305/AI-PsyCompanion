"""心理知识库接口：文档管理与语义检索（RAG）。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import paginate, success
from app.core.security import get_current_user, require_admin
from app.db.session import get_db
from app.schemas.knowledge import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentOut,
    KnowledgeRebuildResult,
    KnowledgeSearchItem,
    KnowledgeSearchRequest,
)
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge", tags=["心理知识库"])


@router.get("/documents", summary="知识文档列表")
def list_documents(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    keyword: str | None = Query(None, description="标题关键字"),
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询知识库文档（文档管理属管理端能力，普通用户仅能检索）。"""
    items, total = KnowledgeService(db).list_documents(page, page_size, keyword=keyword)
    data = [
        KnowledgeDocumentOut.model_validate(item).model_dump(by_alias=True) for item in items
    ]
    return paginate(data, total, page, page_size)


@router.post("/documents", summary="新增知识文档（管理员）")
def create_document(
    payload: KnowledgeDocumentCreate,
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """登记一份知识文档，切片由 /knowledge/rebuild 生成。"""
    document = KnowledgeService(db).create_document(payload)
    return success(
        KnowledgeDocumentOut.model_validate(document).model_dump(by_alias=True),
        message="文档已添加",
    )


@router.delete("/documents/{document_id}", summary="删除知识文档（管理员）")
def delete_document(
    document_id: int,
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """删除文档及其切片。"""
    KnowledgeService(db).delete_document(document_id)
    return success(message="文档已删除")


@router.post("/rebuild", summary="重建知识库索引（管理员）")
def rebuild_index(
    current_user=Depends(require_admin), db: Session = Depends(get_db)
) -> dict:
    """重新切分并向量化全部知识文档。"""
    result = KnowledgeService(db).rebuild_index()
    return success(
        KnowledgeRebuildResult.model_validate(result).model_dump(by_alias=True),
        message="索引已重建",
    )


@router.post("/search", summary="知识库语义检索")
def search_knowledge(
    payload: KnowledgeSearchRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """按问题检索最相关的知识切片。"""
    items = KnowledgeService(db).search(
        payload.query, top_k=payload.top_k, threshold=payload.threshold
    )
    return success(
        [KnowledgeSearchItem.model_validate(item).model_dump(by_alias=True) for item in items]
    )
