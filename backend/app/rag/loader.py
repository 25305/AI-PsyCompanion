"""知识库原始文档加载器。

支持 .txt / .md / .pdf 三类文件，PDF 使用 pypdf 逐页抽取文本。
"""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("app.rag.loader")

# backend 根目录（app/rag/loader.py -> app -> backend）
BACKEND_DIR = Path(__file__).resolve().parents[2]

SUPPORTED_SUFFIXES = (".txt", ".md", ".pdf")


@dataclass
class Document:
    """原始文档。"""

    title: str
    source: str
    content: str


def resolve_raw_dir(raw_dir: Optional[str] = None) -> Path:
    """解析原始文档目录：相对路径按 backend 目录计算。"""
    target = Path(raw_dir or settings.KNOWLEDGE_RAW_DIR)
    if not target.is_absolute():
        target = (BACKEND_DIR / target).resolve()
    return target


def _read_text_file(path: Path) -> str:
    """读取纯文本 / Markdown 文件。"""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        logger.warning("文件编码非 UTF-8，使用忽略模式读取: %s", path.name)
        return path.read_text(encoding="utf-8", errors="ignore")


def _read_pdf_file(path: Path) -> str:
    """读取 PDF 文本内容。"""
    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover - 依赖缺失时降级
        logger.warning("未安装 pypdf，跳过 PDF 文件: %s", path.name)
        return ""

    pages: List[str] = []
    try:
        reader = PdfReader(str(path))
        for page in reader.pages:
            pages.append(page.extract_text() or "")
    except Exception as exc:
        logger.warning("PDF 解析失败 %s: %s", path.name, exc)
        return ""
    return "\n".join(pages)


def load_file(path: str | Path) -> Optional[Document]:
    """加载单个文件，不支持的类型返回 None。"""
    file_path = Path(path)
    if not file_path.is_file():
        return None

    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        return None

    content = _read_pdf_file(file_path) if suffix == ".pdf" else _read_text_file(file_path)
    if not content.strip():
        logger.warning("文件内容为空，已跳过: %s", file_path.name)
        return None

    return Document(title=file_path.stem, source=file_path.name, content=content)


def load_documents(raw_dir: Optional[str] = None) -> List[Document]:
    """加载目录下全部受支持文档，按文件名排序。"""
    target = resolve_raw_dir(raw_dir)
    if not target.exists():
        logger.warning("知识库原始目录不存在: %s", target)
        return []

    documents: List[Document] = []
    for path in sorted(target.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        document = load_file(path)
        if document is not None:
            documents.append(document)

    logger.info("加载知识库文档 %s 篇，目录=%s", len(documents), target)
    return documents
