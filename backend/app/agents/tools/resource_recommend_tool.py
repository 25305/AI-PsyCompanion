"""心理资源推荐工具。"""

from typing import Optional

from pydantic import BaseModel, Field
from sqlalchemy import select

from app.agents.tools.base_tool import BaseTool, jsonable
from app.db.session import SessionLocal
from app.models import EmotionRecord
from app.services.resource_service import ResourceService


class ResourceRecommendArgs(BaseModel):
    """入参模型。"""

    keyword: Optional[str] = Field(None, description="主题关键词，如 焦虑 / 睡眠 / 人际关系")
    category: Optional[str] = Field(None, description="资源分类")
    top_k: int = Field(3, ge=1, le=10, description="推荐条数")
    user_id: Optional[int] = Field(None, description="用户 ID，由 Agent 自动注入")


class ResourceRecommendTool(BaseTool):
    """按关键词 + 用户当前情绪推荐心理资源。"""

    name = "resource_recommend"
    description = "根据用户当前困扰，从资源库中推荐相关的文章、音频或自助练习"
    args_model = ResourceRecommendArgs
    parameters_schema = ResourceRecommendArgs.model_json_schema()

    async def run(self, **kwargs) -> dict:
        args = self.validate_args(kwargs)
        top_k = int(args.get("top_k") or 3)
        keyword = (args.get("keyword") or "").strip() or None
        user_id = args.get("user_id")

        db = SessionLocal()
        try:
            # 个性化：用户最近一次情绪标签也作为检索与排序依据
            emotion = self._latest_emotion(db, user_id)
            service = ResourceService(db)

            items, _ = service.list(
                page=1,
                page_size=max(top_k * 3, 9),
                category=args.get("category"),
                keyword=keyword or emotion,
            )
            if not items and emotion:
                items, _ = service.list(page=1, page_size=max(top_k * 3, 9), category=args.get("category"))

            ranked = sorted(
                items or [], key=lambda item: self._score(item, keyword, emotion), reverse=True
            )[:top_k]

            rows = [
                {
                    "id": getattr(item, "id", None),
                    "title": getattr(item, "title", ""),
                    "type": getattr(item, "type", None),
                    "category": getattr(item, "category", None),
                    "summary": getattr(item, "description", None) or getattr(item, "summary", None),
                    "cover": getattr(item, "cover", None),
                    "url": getattr(item, "url", None),
                }
                for item in ranked
            ]
            return jsonable(
                {
                    "count": len(rows),
                    "emotion": emotion,
                    "items": rows,
                    "fallback": None if rows else "资源库暂无匹配内容，可建议用户稍后再看或引导做呼吸练习。",
                }
            )
        finally:
            db.close()

    @staticmethod
    def _latest_emotion(db, user_id: Optional[int]) -> Optional[str]:
        """取用户最近一次情绪记录的情绪标签。"""
        if not user_id:
            return None
        try:
            row = db.scalars(
                select(EmotionRecord)
                .where(EmotionRecord.user_id == int(user_id))
                .order_by(EmotionRecord.recorded_at.desc(), EmotionRecord.id.desc())
                .limit(1)
            ).first()
        except Exception:
            return None
        return getattr(row, "emotion", None)

    @staticmethod
    def _score(item, keyword: Optional[str], emotion: Optional[str]) -> float:
        """综合关键词命中、情绪匹配与热度打分。"""
        title = getattr(item, "title", "") or ""
        summary = getattr(item, "summary", "") or ""
        tags = getattr(item, "tags", "") or ""
        haystack = f"{title} {summary} {tags}"

        score = 0.0
        if keyword and keyword in haystack:
            score += 5.0
        if emotion and emotion in haystack:
            score += 3.0
        # 热度做轻量加权，避免完全依赖浏览量
        score += min(float(getattr(item, "view_count", 0) or 0), 100.0) / 200.0
        return score
