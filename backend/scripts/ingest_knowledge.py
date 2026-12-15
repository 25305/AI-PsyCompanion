"""导入知识库原始文件并生成切片。

用法（在 backend 目录下）：
    python -m scripts.ingest_knowledge

实际导入逻辑位于 app/rag，本脚本只负责调度与结果统计。
"""

import asyncio
import importlib
import sys
from pathlib import Path
from typing import Any, Callable

# 保证直接运行 python scripts/ingest_knowledge.py 时也能找到 app 包
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# rag 包可能采用的模块名（按顺序探测）
INGEST_MODULE_CANDIDATES = ("app.rag.ingest", "app.rag.pipeline", "app.rag.service")


def load_ingest() -> Callable[[], Any]:
    """在 rag 包中查找异步入口 ingest_documents()。"""
    for module_name in INGEST_MODULE_CANDIDATES:
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        func = getattr(module, "ingest_documents", None)
        if callable(func):
            return func
    raise RuntimeError(
        "未找到 ingest_documents()，请确认 backend/app/rag 已提供知识导入入口"
    )


def _print_stats(stats: Any) -> None:
    """打印导入结果统计。"""
    if isinstance(stats, dict):
        for key, value in stats.items():
            print(f"  {key}: {value}")
    else:
        print(f"  {stats}")


def main() -> None:
    ingest = load_ingest()
    print("开始导入知识文件 ...")
    stats = asyncio.run(ingest())
    print("知识导入完成：")
    _print_stats(stats)


if __name__ == "__main__":
    main()
