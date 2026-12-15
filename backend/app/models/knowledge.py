"""知识库文档与切片表模型。"""

from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, IdMixin


class KnowledgeDocument(IdMixin, CreatedAtMixin, Base):
    """知识库文档，一篇文档会被切分为多个切片。"""

    __tablename__ = "knowledge_documents"

    title: Mapped[str] = mapped_column(String(128), nullable=False, comment="文档标题")
    source: Mapped[str] = mapped_column(String(255), nullable=False, comment="文档来源（文件名或链接）")
    category: Mapped[str] = mapped_column(
        String(32), nullable=False, default="general", comment="文档分类"
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ready",
        comment="状态：pending 处理中 / ready 就绪 / failed 失败",
    )


class KnowledgeChunk(IdMixin, CreatedAtMixin, Base):
    """知识文档切片，embedding_json 存向量数组的 JSON 字符串。"""

    __tablename__ = "knowledge_chunks"

    document_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_documents.id"),
        nullable=False,
        index=True,
        comment="所属文档 ID",
    )
    chunk_index: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="切片序号，从 0 开始"
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="切片文本内容")
    embedding_json: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, default=None, comment="向量 JSON 数组字符串"
    )
