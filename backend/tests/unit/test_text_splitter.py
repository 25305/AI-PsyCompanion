"""TextSplitter 切分逻辑的单元测试。"""

from app.rag.splitter import TextSplitter, split_text

CHUNK_SIZE = 600
CHUNK_OVERLAP = 80

# 不含空白字符的整句，便于验证重叠区内容
SENTENCE = "焦虑时可以先做三次深呼吸，把注意力放回身体感受，再写下一件能够完成的小事。"
LONG_TEXT = SENTENCE * 200


def test_long_text_split_into_multiple_chunks():
    """长文本应被切成多片。"""
    chunks = TextSplitter().split(LONG_TEXT, title="焦虑自助")
    assert len(chunks) > 1


def test_chunk_size_within_limit():
    """每片长度不超过 chunk_size（含重叠容忍）。"""
    splitter = TextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    chunks = splitter.split(LONG_TEXT)
    for chunk in chunks:
        assert len(chunk["content"]) <= CHUNK_SIZE


def test_chunk_index_is_continuous():
    """切片序号从 0 开始且连续。"""
    chunks = TextSplitter().split(LONG_TEXT)
    indexes = [chunk["chunk_index"] for chunk in chunks]
    assert indexes == list(range(len(chunks)))


def test_adjacent_chunks_overlap():
    """相邻切片应有公共内容（重叠生效）。"""
    chunks = TextSplitter().split(LONG_TEXT)
    first, second = chunks[0]["content"], chunks[1]["content"]
    # 重叠 80 字，取尾部 20 字应出现在下一片开头区域
    assert first[-20:] in second


def test_empty_text_returns_empty_list():
    """空文本与纯空白文本返回空列表。"""
    splitter = TextSplitter()
    assert splitter.split("") == []
    assert splitter.split("   \n\n  ") == []


def test_short_text_single_chunk():
    """短文本只切出一片。"""
    chunks = TextSplitter().split("今天有点焦虑。", title="短文本")
    assert len(chunks) == 1
    assert chunks[0]["content"] == "今天有点焦虑。"
    assert chunks[0]["chunk_index"] == 0


def test_title_propagated_to_chunks():
    """标题会写入每个切片，便于检索时回溯来源。"""
    chunks = TextSplitter().split(LONG_TEXT, title="考试焦虑手册")
    assert chunks
    assert all(chunk["title"] == "考试焦虑手册" for chunk in chunks)


def test_paragraph_aggregation_respects_limit():
    """短段落会被聚合，且聚合后不超过上限。"""
    paragraphs = [f"第{index}段：" + SENTENCE for index in range(20)]
    text = "\n\n".join(paragraphs)
    chunks = TextSplitter().split(text)
    assert len(chunks) >= 2
    for chunk in chunks:
        assert len(chunk["content"]) <= CHUNK_SIZE


def test_split_text_helper_returns_strings():
    """模块级 split_text 只返回文本列表。"""
    pieces = split_text(LONG_TEXT)
    assert all(isinstance(piece, str) and piece for piece in pieces)
    assert len(pieces) > 1


def test_chunk_overlap_is_clamped():
    """重叠长度不会超过 chunk_size 的一半。"""
    splitter = TextSplitter(chunk_size=200, chunk_overlap=999)
    assert splitter.chunk_size == 200
    assert splitter.chunk_overlap == 100
