"""文本切分(任务 3-07):每片 500-800 字、相邻切片重叠 80 字。"""
import re

MIN_CHARS = 500
MAX_CHARS = 800
OVERLAP = 80

_SENT_END = re.compile(r"(?<=[。!?！？;；\n])")
_WS = re.compile(r"\s+")


def split_text(text: str, min_chars: int = MIN_CHARS, max_chars: int = MAX_CHARS, overlap: int = OVERLAP) -> list[str]:
    """按句切分并按字数聚合成切片。

    - 每片目标 500-800 字
    - 相邻切片重叠 80 字(上一片末尾 80 字作为下一片开头)
    - 不足 500 字的短文整体为一片
    """
    if overlap >= max_chars:
        raise ValueError("overlap 必须小于 max_chars")
    text = _WS.sub(" ", text).strip()
    if not text:
        return []

    sentences = [s.strip() for s in _SENT_END.split(text) if s.strip()]
    chunks: list[str] = []
    buf = ""
    for s in sentences:
        # 超长句先按窗口切开
        while len(s) > max_chars:
            chunks.append(s[:max_chars])
            s = s[max_chars - overlap:]
        if not s:
            continue
        if buf:
            cand = buf + s
            if len(cand) <= max_chars:
                buf = cand
            elif len(buf) >= min_chars:
                chunks.append(buf)
                buf = buf[-overlap:] + s
            else:
                # buf 未达最小长度,硬拼再切
                chunks.append(cand[:max_chars])
                buf = cand[max_chars - overlap:]
        else:
            buf = s
    if buf:
        chunks.append(buf)

    # 末尾过短的切片并入前一片(总长不超上限)
    if len(chunks) >= 2 and len(chunks[-1]) < min_chars and len(chunks[-1]) + len(chunks[-2]) <= max_chars:
        tail = chunks.pop()
        chunks[-1] += tail
    return chunks
