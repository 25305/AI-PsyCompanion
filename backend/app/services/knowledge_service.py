"""知识库管理业务逻辑：文档管理、索引重建与检索。

说明：向量化与检索在 ``app.rag`` 中以异步方式实现，
这里通过 :func:`app.services.run_sync` 桥接到同步方法，保持路由层调用简单。
"""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError
from app.core.logging import get_logger
from app.models import KnowledgeDocument
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.knowledge import KnowledgeRebuildResult, KnowledgeSearchItem
from app.services import build_model, normalize_page, run_sync

logger = get_logger("app.services.knowledge")


class KnowledgeService:
    """知识文档与切片索引管理。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = KnowledgeRepository(db)

    # ---------- 文档 ----------
    def list_documents(
        self,
        page: int = 1,
        page_size: int = 10,
        keyword: Optional[str] = None,
    ):
        """分页查询知识文档。"""
        return normalize_page(
            self.repo.list_documents(
                page=page, page_size=page_size, keyword=(keyword or "").strip() or None
            )
        )

    def create_document(self, payload):
        """新增知识文档并完成向量化入库。"""
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        title = (data.get("title") or "").strip()
        source = (data.get("source") or "").strip()
        content = (data.get("content") or "").strip()
        if not title or not source:
            raise BadRequestError("文档标题与来源不能为空")
        if not content:
            raise BadRequestError("文档内容不能为空")

        data["title"] = title
        data["source"] = source
        data["content"] = content
        # 切片入库完成前标记为处理中
        data["status"] = "processing"

        document = self.repo.create_document(build_model(KnowledgeDocument, data))

        # TODO: 大文档向量化耗时较长，生产环境应交给后台任务队列（如 Celery）
        try:
            from app.rag.ingest import ingest_document

            result = run_sync(
                ingest_document(getattr(document, "id"), title, content, source=source)
            )
            chunks = int((result or {}).get("chunks") or 0)
            if chunks > 0:
                self.repo.update(document, {"status": "ready"})
        except Exception as exc:  # 向量化失败时保留文档，便于后续重建索引
            self.db.rollback()
            logger.warning("知识文档向量化失败: %s", exc)
            try:
                self.repo.update(document, {"status": "failed"})
            except Exception:
                self.db.rollback()

        return document

    def delete_document(self, document_id: int) -> None:
        """删除知识文档及其切片。"""
        document = self.repo.get_document(document_id)
        if document is None:
            raise NotFoundError("知识文档不存在")
        # 仓储层删除文档时会先清理切片
        self.repo.delete_document(document)

    # ---------- 索引 ----------
    def rebuild_index(self) -> KnowledgeRebuildResult:
        """清空切片后重新导入 database/knowledge/raw 下的全部文档。"""
        # TODO: 重建期间读写会短暂互相影响，生产环境可改为双表切换（影子索引）
        self.repo.clear_all()

        summary = {"documents": 0, "chunks": 0, "skipped": 0, "errors": 0}
        try:
            from app.rag.ingest import ingest_documents

            summary.update(run_sync(ingest_documents()) or {})
        except Exception as exc:
            logger.exception("知识库重建失败: %s", exc)
            raise BadRequestError("知识库重建失败，请检查原始文档目录与向量模型配置") from exc

        return KnowledgeRebuildResult(
            documents=int(summary.get("documents") or 0),
            chunks=int(summary.get("chunks") or 0),
        )

    # ---------- 检索 ----------
    def search(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.2,
    ) -> List[KnowledgeSearchItem]:
        """检索知识库切片，返回统一的结果模型列表。"""
        text = (query or "").strip()
        if not text:
            return []

        from app.rag.retriever import Retriever

        try:
            rows = run_sync(Retriever(self.db).search(text, top_k=top_k, threshold=threshold))
        except Exception as exc:
            # 检索失败（如向量模型未配置）时降级为空结果，不阻塞对话
            logger.warning("知识库检索失败: %s", exc)
            return []

        return [
            KnowledgeSearchItem(
                title=row.get("title") or "",
                content=row.get("content") or "",
                score=float(row.get("score") or 0.0),
                source=row.get("source") or "",
            )
            for row in rows or []
        ]
