"""检索效果评测(任务 3-10):统计命中率与引用正确率。

- 命中:期望文档出现在 Top-5 结果中 → 命中率 = 命中数 / 总数
- 引用正确:期望文档为第 1 条结果 → 引用正确率 = 引用正确数 / 总数
- 无命中兜底:与知识库无关的提问应触发 fallback 而不编造

用法:
    .venv/Scripts/python scripts/eval_retrieval.py
    .venv/Scripts/python scripts/eval_retrieval.py --threshold 0.30
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings
from app.database import SessionLocal
from app.rag.index import knowledge_index


def main() -> int:
    parser = argparse.ArgumentParser(description="检索评测")
    parser.add_argument("--threshold", type=float, default=None, help="相似度阈值(默认取 .env 配置)")
    parser.add_argument("--top-k", type=int, default=5, help="TopK")
    args = parser.parse_args()

    threshold = args.threshold if args.threshold is not None else settings.search_threshold
    data = json.loads((Path(__file__).parent.parent / "tests" / "data" / "eval_questions.json").read_text(encoding="utf-8"))
    items = data["items"]

    db = SessionLocal()
    try:
        n_chunks = knowledge_index.reload(db)
    finally:
        db.close()
    print(f"评测集 {len(items)} 条,索引切片 {n_chunks} 个,TopK={args.top_k},阈值={threshold}\n")

    hits = 0
    top1 = 0
    rows = []
    for item in items:
        results, fallback = knowledge_index.search(item["question"], top_k=args.top_k, threshold=threshold)
        titles = [r["title"] for r in results]
        is_hit = item["expected_doc"] in titles
        is_top1 = bool(titles) and titles[0] == item["expected_doc"]
        hits += is_hit
        top1 += is_top1
        rows.append((item["question"], item["expected_doc"], titles, is_hit))

    hit_rate = hits / len(items)
    top1_rate = top1 / len(items)
    print(f"命中率(Top-{args.top_k}): {hits}/{len(items)} = {hit_rate:.1%}")
    print(f"引用正确率(Top-1):  {top1}/{len(items)} = {top1_rate:.1%}")
    print()
    print("未命中明细:")
    for q, expect, titles, is_hit in rows:
        if not is_hit:
            print(f"  [MISS] 「{q}」 期望《{expect}》 实际 Top-5: {titles}")

    # 兜底验证:与知识库完全无关的提问不应编造命中
    noise_results, noise_fallback = knowledge_index.search(
        "NBA总决赛几点开始?詹姆斯拿了多少分", top_k=args.top_k, threshold=threshold
    )
    print()
    print(f"无命中兜底测试(无关提问): fallback={noise_fallback}, 返回条数={len(noise_results)}")

    passed = hit_rate >= 0.80 and noise_fallback
    print(f"\n结论: {'通过(命中率≥80% 且无关提问正确兜底)' if passed else '未达标'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
