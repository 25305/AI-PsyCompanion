"""心理资源推荐工具。"""

from typing import Optional

from pydantic import BaseModel, Field

from app.agents.tools.base_tool import BaseTool, jsonable
from app.db.session import SessionLocal
from app.services.resource_service import ResourceService


class ResourceRecommendArgs(BaseModel):
    """入参模型。"""

    keyword: Optional[str] = Field(None, description="主题关键词，如 焦虑 / 睡眠 / 人际关系")
    category: Optional[str] = Field(None, description="资源分类")
    top_k: int = Field(3, ge=1, le=10, description="推荐条数")
    user_id: Optional[int] = Field(None, description="用户 ID，由 Agent 自动注入")


class ResourceRecommendTool(BaseTool):
    """按关键词推荐心理资源。"""

    name = "resource_recommend"
    description = "根据用户当前困扰，从资源库中推荐相关的文章、音频或自助练习"
    args_model = ResourceRecommendArgs
    parameters_schema = ResourceRecommendArgs.model_json_schema()

    async def run(self, **kwargs) -> dict:
        args = self.validate_args(kwargs)
        db = SessionLocal()
        try:
            items, _ = ResourceService(db).list(
                page=1,
                page_size=int(args.get("top_k") or 3),
                category=args.get("category"),
                keyword=args.get("keyword"),
            )
            rows = [
                {
                    "id": getattr(item, "id", None),
                    "title": getattr(item, "title", ""),
                    "category": getattr(item, "category", None),
                    "summary": getattr(item, "description", None) or getattr(item, "summary", None),
                    "cover": getattr(item, "cover", None),
                }
                for item in items or []
            ]
            # TODO: 结合用户情绪标签做个性化排序（当前仅按关键词匹配）
            return jsonable({"count": len(rows), "items": rows})
        finally:
            db.close()
