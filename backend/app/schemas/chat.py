"""对话流式接口与 SSE 事件模型。"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ChatStreamRequest(BaseModel):
    """发起流式对话。"""

    model_config = ConfigDict(populate_by_name=True)

    conversation_id: Optional[int] = Field(
        default=None, alias="conversationId", description="会话 ID，为空则新建会话"
    )
    content: str = Field(min_length=1, description="用户输入内容")


class ChatStopRequest(BaseModel):
    """停止生成。"""

    model_config = ConfigDict(populate_by_name=True)

    conversation_id: int = Field(alias="conversationId", description="会话 ID")


# ---------- SSE 事件 ----------
class DeltaEvent(BaseModel):
    """增量文本事件。"""

    model_config = ConfigDict(populate_by_name=True)

    content: str = Field(default="", description="本次增量文本")


class ToolEvent(BaseModel):
    """工具调用事件。"""

    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(description="工具名称")
    status: str = Field(default="running", description="状态：running/success/failed")
    message: str = Field(default="", description="补充说明")


class RefEvent(BaseModel):
    """知识库引用事件。"""

    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(default="", description="来源标题")
    content: str = Field(default="", description="引用片段")
    score: float = Field(default=0.0, description="相似度得分")
    source: str = Field(default="", description="来源标识")


class DoneEvent(BaseModel):
    """生成结束事件。"""

    model_config = ConfigDict(populate_by_name=True)

    conversation_id: int = Field(alias="conversationId", description="会话 ID")
    message_id: int = Field(alias="messageId", description="生成的助手消息 ID")


class ErrorEvent(BaseModel):
    """错误事件。"""

    model_config = ConfigDict(populate_by_name=True)

    code: int = Field(description="错误码")
    message: str = Field(description="错误信息")
