"""文本清洗：去页眉页脚重复行、空行与多余空白。"""

import re
from typing import List

from app.core.logging import get_logger
from app.rag.loader import Document

logger = get_logger("app.rag.cleaner")

# 重复次数达到该值且长度较短的整行，视为页眉 / 页脚
_REPEAT_THRESHOLD = 3
_HEADER_MAX_LENGTH = 40

_MULTI_BLANK_RE = re.compile(r"\n{3,}")
_TRAILING_SPACE_RE = re.compile(r"[ \t]+\n")
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_PAGE_NO_RE = re.compile(r"^\s*[-—]?\s*\d{1,3}\s*[-—]?\s*$")


def _drop_repeated_lines(lines: List[str]) -> List[str]:
    """去掉重复出现的短行（页眉、页脚、水印）。"""
    counter: dict = {}
    for line in lines:
        key = line.strip()
        if 0 < len(key) <= _HEADER_MAX_LENGTH:
            counter[key] = counter.get(key, 0) + 1

    repeated = {key for key, count in counter.items() if count >= _REPEAT_THRESHOLD}
    if not repeated:
        return lines
    return [line for line in lines if line.strip() not in repeated]


def clean_text(text: str) -> str:
    """清洗单篇文本。"""
    if not text:
        return ""

    # 统一换行符，去零宽字符
    content = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u200b", "")

    lines = content.split("\n")
    lines = [line for line in lines if not _PAGE_NO_RE.match(line)]
    lines = _drop_repeated_lines(lines)

    content = "\n".join(line.rstrip() for line in lines)
    content = _TRAILING_SPACE_RE.sub("\n", content)
    content = _MULTI_SPACE_RE.sub(" ", content)
    content = _MULTI_BLANK_RE.sub("\n\n", content)
    return content.strip()


def clean_documents(docs: List[Document]) -> List[Document]:
    """批量清洗文档，丢弃清洗后为空的内容。"""
    cleaned: List[Document] = []
    for doc in docs or []:
        content = clean_text(doc.content)
        if not content:
            logger.warning("清洗后内容为空，已跳过: %s", doc.source)
            continue
        cleaned.append(Document(title=doc.title, source=doc.source, content=content))
    logger.info("文本清洗完成: %s -> %s 篇", len(docs or []), len(cleaned))
    return cleaned
