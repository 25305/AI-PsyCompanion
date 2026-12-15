"""知识库相关的请求与响应模型。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocumentCreate(BaseModel):
    """新增知识文档（原始文本一次性入库并切片）。"""

    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(max_length=128, description="文档标题")
    source: str = Field(max_length=255, description="文档来源（文件名或链接）")
    category: str = Field(default="general", max_length=32, description="文档分类")
    content: str = Field(min_length=1, description="文档原始文本")
    status: str = Field(
        default="ready", description="状态：pending 处理中 / ready 就绪 / failed 失败"
    )


class KnowledgeDocumentOut(BaseModel):
    """知识文档输出。"""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    title: str
    source: str
    category: str = "general"
    status: str = "ready"
    chunk_count: int = Field(default=0, alias="chunkCount", description="切片数量")
    created_at: Optional[datetime] = Field(default=None, alias="createdAt")


class KnowledgeSearchRequest(BaseModel):
    """知识库检索请求。"""

    model_config = ConfigDict(populate_by_name=True)

    query: str = Field(min_length=1, description="检索问题")
    top_k: int = Field(default=5, alias="topK", ge=1, le=50, description="返回条数")
    threshold: float = Field(default=0.2, ge=0, le=1, description="相似度阈值")


class KnowledgeSearchItem(BaseModel):
    """知识库检索结果项。"""

    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(default="", description="来源文档标题")
    content: str = Field(default="", description="命中片段")
    score: float = Field(default=0.0, description="相似度得分")
    source: str = Field(default="", description="来源标识")


class KnowledgeRebuildResult(BaseModel):
    """索引重建结果。"""

    model_config = ConfigDict(populate_by_name=True)

    documents: int = Field(default=0, description="处理文档数")
    chunks: int = Field(default=0, description="处理切片数")
