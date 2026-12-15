"""情绪统计工具（基于 StatsService）。"""

from typing import Optional

from pydantic import BaseModel, Field

from app.agents.tools.base_tool import BaseTool, jsonable
from app.core.exceptions import BadRequestError, NotFoundError
from app.db.session import SessionLocal
from app.models import User
from app.services.stats_service import StatsService


class EmotionStatsArgs(BaseModel):
    """入参模型。"""

    range: str = Field("week", description="统计范围：week（近 7 天）/ month（近 30 天）")
    user_id: Optional[int] = Field(None, description="用户 ID，由 Agent 自动注入")


class EmotionStatsTool(BaseTool):
    """情绪趋势与分布统计。"""

    name = "emotion_stats"
    description = "统计用户最近的情绪趋势（按日强度）与情绪类型分布"
    args_model = EmotionStatsArgs
    parameters_schema = EmotionStatsArgs.model_json_schema()

    async def run(self, **kwargs) -> dict:
        args = self.validate_args(kwargs)
        user_id = args.get("user_id")
        if not user_id:
            raise BadRequestError("情绪统计需要用户上下文（user_id）")

        db = SessionLocal()
        try:
            user = db.get(User, int(user_id))
            if user is None:
                raise NotFoundError("用户不存在")

            service = StatsService(db)
            trend = service.emotion_trend(user, range=args.get("range") or "week")
            category = service.emotion_category(user)

            trend_data = trend.model_dump() if hasattr(trend, "model_dump") else dict(trend or {})
            category_data = (
                category.model_dump() if hasattr(category, "model_dump") else dict(category or {})
            )
            return jsonable(
                {
                    "trend": trend_data,
                    "category": category_data,
                    "change": self._analyze_change(trend_data),
                }
            )
        finally:
            db.close()

    @staticmethod
    def _analyze_change(trend: dict) -> dict:
        """对趋势做环比分析：比较区间前半段与后半段的平均情绪得分。"""
        points = (trend or {}).get("points") or []
        scores = [
            float(point.get("score") or 0)
            for point in points
            if isinstance(point, dict) and int(point.get("count") or 0) > 0
        ]
        if len(scores) < 2:
            return {"available": False, "message": "有效记录不足，暂不做环比分析"}

        middle = len(scores) // 2
        earlier = sum(scores[:middle]) / max(len(scores[:middle]), 1)
        later = sum(scores[middle:]) / max(len(scores[middle:]), 1)
        delta = round(later - earlier, 2)

        if delta <= -0.5:
            direction, advice = "down", "近期情绪得分下降，建议多关注并主动关心用户状态。"
        elif delta >= 0.5:
            direction, advice = "up", "近期情绪得分有所回升，可以给予肯定与鼓励。"
        else:
            direction, advice = "flat", "近期情绪基本平稳，可继续保持陪伴与记录。"

        return {
            "available": True,
            "earlier_avg": round(earlier, 2),
            "later_avg": round(later, 2),
            "delta": delta,
            "direction": direction,
            "advice": advice,
        }
