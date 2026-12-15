"""重建知识库索引：清空 knowledge_chunks 后重新导入 knowledge/documents。

用法（在 backend 目录下）：
    python -m scripts.rebuild_knowledge_index
"""

import asyncio
import sys
from pathlib import Path

# 保证直接运行 python scripts/rebuild_knowledge_index.py 时也能找到 app 包
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, func, select  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.models.knowledge_chunk import KnowledgeChunk  # noqa: E402
from app.models.knowledge_document import KnowledgeDocument  # noqa: E402
from scripts.ingest_knowledge import load_ingest  # noqa: E402


def _clear_chunks() -> int:
    """清空全部知识切片，返回删除条数。"""
    db = SessionLocal()
    try:
        deleted = db.execute(delete(KnowledgeChunk)).rowcount or 0
        db.commit()
        return deleted
    finally:
        db.close()


def _count_all() -> tuple[int, int]:
    """统计当前文档数与切片数。"""
    db = SessionLocal()
    try:
        documents = db.scalar(select(func.count()).select_from(KnowledgeDocument)) or 0
        chunks = db.scalar(select(func.count()).select_from(KnowledgeChunk)) or 0
        return documents, chunks
    finally:
        db.close()


def main() -> None:
    ingest = load_ingest()

    removed = _clear_chunks()
    print(f"已清空知识切片：{removed} 条")

    print("开始重新导入 knowledge/documents ...")
    asyncio.run(ingest())

    documents, chunks = _count_all()
    print(f"重建完成：documents={documents}, chunks={chunks}")


if __name__ == "__main__":
    main()
