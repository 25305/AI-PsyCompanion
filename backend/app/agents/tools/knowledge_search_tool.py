"""知识库检索工具。"""

from pydantic import BaseModel, Field

from app.agents.tools.base_tool import BaseTool, jsonable
from app.db.session import SessionLocal
from app.services.knowledge_service import KnowledgeService


class KnowledgeSearchArgs(BaseModel):
    """入参模型。"""

    query: str = Field(..., min_length=1, description="检索关键词或问题")
    top_k: int = Field(5, ge=1, le=10, description="返回条数")


class KnowledgeSearchTool(BaseTool):
    """知识库检索工具。"""

    name = "knowledge_search"
    description = "从心理健康知识库中检索相关的科普内容与自助方法"
    args_model = KnowledgeSearchArgs
    parameters_schema = KnowledgeSearchArgs.model_json_schema()

    async def run(self, **kwargs) -> dict:
        args = self.validate_args(kwargs)
        db = SessionLocal()
        try:
            items = KnowledgeService(db).search(args["query"], top_k=args["top_k"])
            rows = []
            for item in items or []:
                content = getattr(item, "content", None) or getattr(item, "text", "") or ""
                rows.append(
                    {
                        "title": getattr(item, "title", "") or "",
                        "content": content,
                        "score": getattr(item, "score", None),
                        "source": getattr(item, "source", None),
                    }
                )
            # 命中为空时给出兜底话术，避免 Agent 生成"资料里没有提到"的机械回复
            if not rows:
                return jsonable(
                    {
                        "count": 0,
                        "items": [],
                        "fallback": (
                            "知识库暂未检索到直接相关的资料，"
                            "可以先用倾听与共情回应，或引导用户描述更多细节后再检索。"
                        ),
                    }
                )
            return jsonable({"count": len(rows), "items": rows})
        finally:
            db.close()
