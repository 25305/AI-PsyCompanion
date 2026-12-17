"""知识库入库脚本(任务 3-07):清洗 → 切分 → 向量化 → 入库。

处理所有 status != 'ready' 的文档;重复执行不产生重复切片(事务内先删旧切片再插入)。
用法:
    .venv/Scripts/python scripts/ingest_knowledge.py            # 增量入库
    .venv/Scripts/python scripts/ingest_knowledge.py --rebuild  # 全量重建
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.models import KnowledgeDoc
from app.rag.index import knowledge_index
from app.services.knowledge import ingest_doc, rebuild_all


def main() -> int:
    parser = argparse.ArgumentParser(description="知识库入库与索引重建")
    parser.add_argument("--rebuild", action="store_true", help="全量重建所有文档")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.rebuild:
            stats = rebuild_all(db)
            print(f"全量重建完成: 共 {stats['total']} 篇,ready {stats['ready']},failed {stats['failed']}")
        else:
            from sqlalchemy import select

            docs = db.scalars(select(KnowledgeDoc).where(KnowledgeDoc.status != "ready")).all()
            if not docs:
                print("没有待入库的文档")
                return 0
            for doc in docs:
                ingest_doc(doc, db, commit=True)
                db.refresh(doc)
                print(f"  [{doc.status}] 《{doc.title}》 切片数 {doc.chunk_count}")
        print(f"内存索引切片总数: {knowledge_index.chunk_count}")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
