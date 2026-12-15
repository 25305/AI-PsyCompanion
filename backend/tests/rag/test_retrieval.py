"""RAG 测试：评估用例文件校验、空库检索与关键词降级召回。"""

import asyncio
import json
from pathlib import Path

from app.models import KnowledgeChunk, KnowledgeDocument
from app.rag.evaluator import load_cases
from app.rag.retriever import Retriever
from app.rag.splitter import TextSplitter

CASES_PATH = Path(__file__).resolve().parent / "retrieval_cases.json"
MIN_CASES = 20


def _read_cases() -> list:
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def test_cases_file_exists():
    """评估用例文件必须存在。"""
    assert CASES_PATH.is_file()


def test_cases_structure_valid():
    """用例不少于 20 条，且字段类型正确。"""
    cases = _read_cases()
    assert isinstance(cases, list)
    assert len(cases) >= MIN_CASES

    for case in cases:
        assert isinstance(case, dict)
        assert isinstance(case.get("question"), str) and case["question"].strip()
        keywords = case.get("expected_keywords")
        assert isinstance(keywords, list) and keywords
        for keyword in keywords:
            assert isinstance(keyword, str) and keyword.strip()


def test_evaluator_loads_all_cases():
    """evaluator.load_cases 能解析全部用例。"""
    cases = load_cases()
    assert len(cases) >= MIN_CASES
    assert all(set(case) == {"question", "expected_keywords"} for case in cases)


def test_retriever_returns_empty_on_empty_knowledge_base(db):
    """空知识库下检索返回空列表，不抛异常。"""
    results = asyncio.run(Retriever(db).search("考试焦虑睡不着怎么办"))
    assert results == []


def test_retriever_keyword_fallback_recall(db):
    """未配置 Embedding 时按关键词降级，能召回相关切片。"""
    content = (
        "考试前出现焦虑与失眠时，可以先做 4-7-8 呼吸练习：吸气四秒、屏息七秒、呼气八秒，"
        "帮助身体放松。如果焦虑持续影响睡眠，建议预约学校心理中心的咨询师。"
    )
    chunks = TextSplitter().split(content, title="考试焦虑与失眠自助")
    assert chunks

    document = KnowledgeDocument(
        title="考试焦虑与失眠自助", source="exam_anxiety.md", category="exam", status="ready"
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    db.add_all(
        [
            KnowledgeChunk(
                document_id=document.id,
                chunk_index=chunk["chunk_index"],
                content=chunk["content"],
                embedding_json="[]",
            )
            for chunk in chunks
        ]
    )
    db.commit()

    results = asyncio.run(Retriever(db).search("考试焦虑失眠怎么办", top_k=3))
    assert results
    assert results[0]["score"] > 0
    assert results[0]["title"] == "考试焦虑与失眠自助"

    merged = "\n".join(item["content"] for item in results)
    assert "焦虑" in merged
    assert "失眠" in merged
