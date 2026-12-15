"""检索效果评估。

测试用例文件：backend/tests/rag/retrieval_cases.json
结构示例：
[
  {"question": "考试前很焦虑睡不着怎么办？", "expected_keywords": ["焦虑", "睡眠", "放松"]}
]
"""

import asyncio
import json
from pathlib import Path
from typing import List, Optional

from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.rag.retriever import Retriever

logger = get_logger("app.rag.evaluator")

# backend 根目录（app/rag/evaluator.py -> app -> backend）
BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CASES_PATH = BACKEND_DIR / "tests" / "rag" / "retrieval_cases.json"


def load_cases(path: Optional[str] = None) -> List[dict]:
    """读取评估用例，文件缺失时返回空列表。"""
    target = Path(path) if path else DEFAULT_CASES_PATH
    if not target.is_absolute():
        target = (BACKEND_DIR / target).resolve()

    if not target.exists():
        logger.warning("评估用例文件不存在: %s", target)
        return []

    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except ValueError as exc:
        logger.warning("评估用例解析失败: %s", exc)
        return []

    if isinstance(data, dict):
        data = data.get("cases") or []

    cases = []
    for item in data or []:
        if isinstance(item, dict) and item.get("question"):
            keywords = item.get("expected_keywords") or []
            cases.append(
                {
                    "question": str(item["question"]),
                    "expected_keywords": [str(word) for word in keywords],
                }
            )
    return cases


async def evaluate(top_k: int = 5) -> dict:
    """计算检索命中率与关键词覆盖率。"""
    cases = load_cases()
    if not cases:
        logger.warning("没有可用的评估用例，命中率为 0")
        return {"total": 0, "hits": 0, "hit_rate": 0.0, "keyword_coverage": 0.0, "details": []}

    db = SessionLocal()
    try:
        retriever = Retriever(db)
        details: List[dict] = []
        hits = 0
        coverage_sum = 0.0

        for case in cases:
            question = case["question"]
            keywords = case["expected_keywords"]
            results = await retriever.search(question, top_k=top_k)
            merged = "\n".join(
                f"{item.get('title') or ''}\n{item.get('content') or ''}" for item in results
            )
            matched = [word for word in keywords if word and word in merged]
            coverage = len(matched) / len(keywords) if keywords else 0.0
            hit = bool(matched)
            hits += 1 if hit else 0
            coverage_sum += coverage
            details.append(
                {
                    "question": question,
                    "hit": hit,
                    "matched_keywords": matched,
                    "coverage": round(coverage, 3),
                    "top_titles": [item.get("title") for item in results[:3]],
                }
            )
    finally:
        db.close()

    total = len(details)
    return {
        "total": total,
        "hits": hits,
        "hit_rate": round(hits / total, 3) if total else 0.0,
        "keyword_coverage": round(coverage_sum / total, 3) if total else 0.0,
        "top_k": top_k,
        "details": details,
    }


async def _main() -> None:
    """命令行入口：打印评估统计。"""
    report = await evaluate()
    print("=" * 48)
    print(f"检索评估用例数: {report['total']}")
    print(f"命中条数: {report['hits']}")
    print(f"命中率: {report['hit_rate']}")
    print(f"关键词平均覆盖率: {report['keyword_coverage']}")
    print("=" * 48)
    for item in report["details"]:
        flag = "命中" if item["hit"] else "未命中"
        print(f"[{flag}] {item['question']} -> {item['matched_keywords']}")


if __name__ == "__main__":
    asyncio.run(_main())
