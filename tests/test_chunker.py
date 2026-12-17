"""切分器单元测试(任务 3-07):每片 500-800 字、重叠 80 字。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.rag.chunker import split_text  # noqa: E402


def make_text(n: int) -> str:
    """生成 n 个句子的文本,每句约 30 字。"""
    sentences = []
    for i in range(n):
        sentences.append(f"这是第{i}句话,用来测试文本切分功能是否正常,每个句子大约三十个字符。")
    return "".join(sentences)


def test_short_text_is_single_chunk():
    text = make_text(5)  # ~150 字
    chunks = split_text(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_long_text_splits_within_bounds():
    text = make_text(60)  # ~1800 字
    chunks = split_text(text)
    assert len(chunks) >= 2
    for c in chunks[:-1]:
        assert 500 <= len(c) <= 800, f"切片长度 {len(c)} 超出 500-800"


def test_overlap_80_chars():
    text = make_text(60)
    chunks = split_text(text)
    # 后一片开头 80 字应等于前一片末尾 80 字
    for prev, nxt in zip(chunks, chunks[1:]):
        assert nxt[:80] == prev[-80:], "相邻切片未保持 80 字重叠"


def test_whitespace_normalized():
    text = "句子一。\n\n  句子二。\t句子三。"
    chunks = split_text(text)
    assert len(chunks) == 1
    assert "\t" not in chunks[0]


def test_empty_text():
    assert split_text("") == []
    assert split_text("   \n  ") == []
