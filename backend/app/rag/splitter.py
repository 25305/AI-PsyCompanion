"""文本切分：按段落 / 句号优先断开，块大小 500—800 字，重叠 80 字。"""

from typing import List, Optional

from app.core.logging import get_logger

logger = get_logger("app.rag.splitter")

# 段末标点：优先在这些字符后断开
SENTENCE_ENDINGS = ("。", "！", "？", "；", "!", "?", ";", "\n", ".", "…")


class TextSplitter:
    """滑动窗口切分器。"""

    def __init__(self, chunk_size: int = 600, chunk_overlap: int = 80) -> None:
        self.chunk_size = max(100, int(chunk_size))
        self.chunk_overlap = max(0, min(int(chunk_overlap), self.chunk_size // 2))

    # ---------- 对外接口 ----------
    def split(self, text: str, title: Optional[str] = None) -> List[dict]:
        """切分文本，返回 [{"chunk_index", "content", "title"}, ...]。"""
        content = (text or "").strip()
        if not content:
            return []

        pieces = self._split_by_paragraph(content)
        chunks: List[dict] = []
        for index, piece in enumerate(pieces):
            chunks.append(
                {
                    "chunk_index": index,
                    "content": piece,
                    "title": title or "",
                }
            )
        return chunks

    # ---------- 内部实现 ----------
    def _split_by_paragraph(self, text: str) -> List[str]:
        """先按段落聚合，再对超长段落做句级切分。"""
        paragraphs = [item.strip() for item in text.split("\n\n") if item.strip()]
        if not paragraphs:
            paragraphs = [text.strip()]

        chunks: List[str] = []
        buffer = ""
        for paragraph in paragraphs:
            if len(paragraph) > self.chunk_size:
                # 先落盘已有缓冲
                if buffer:
                    chunks.append(buffer.strip())
                    buffer = ""
                chunks.extend(self._split_long_text(paragraph))
                continue

            candidate = f"{buffer}\n\n{paragraph}" if buffer else paragraph
            if len(candidate) <= self.chunk_size:
                buffer = candidate
            else:
                if buffer:
                    chunks.append(buffer.strip())
                buffer = paragraph

        if buffer.strip():
            chunks.append(buffer.strip())

        return [chunk for chunk in chunks if chunk]

    def _split_long_text(self, text: str) -> List[str]:
        """长段落滑动切分，尽量落在句末标点。"""
        if len(text) <= self.chunk_size:
            return [text.strip()]

        chunks: List[str] = []
        start = 0
        length = len(text)
        while start < length:
            end = min(start + self.chunk_size, length)
            if end < length:
                window = text[start:end]
                best_break = max(window.rfind(mark) for mark in SENTENCE_ENDINGS)
                # 断点不能太靠前，否则会产生过碎的块
                if best_break >= int(self.chunk_size * 0.5):
                    end = start + best_break + 1

            piece = text[start:end].strip()
            if piece:
                chunks.append(piece)
            if end >= length:
                break
            start = max(0, end - self.chunk_overlap)

        return chunks


def split_text(text: str, chunk_size: int = 600, chunk_overlap: int = 80) -> List[str]:
    """模块级便捷函数，只返回文本块列表。"""
    splitter = TextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return [item["content"] for item in splitter.split(text)]
