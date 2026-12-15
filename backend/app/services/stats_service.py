"""情绪统计业务逻辑：趋势与分类占比。"""

from builtins import range as _range
from datetime import date, datetime, time, timedelta
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.repositories.emotion_repository import EmotionRepository
from app.schemas.emotion import (
    EmotionCategoryItem,
    EmotionCategoryResult,
    EmotionTrendPoint,
    EmotionTrendResult,
)
from app.services import fit_model

logger = get_logger("app.services.stats")

# 范围 -> 统计天数
RANGE_DAYS = {"week": 7, "month": 30}


class StatsService:
    """情绪统计分析。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.emotion_repo = EmotionRepository(db)

    # ---------- 趋势 ----------
    def emotion_trend(self, user, range: str = "week") -> EmotionTrendResult:
        """按日聚合情绪强度，返回趋势数据。

        score = 当日强度均值 * 5（保留一位小数），无记录的日期补 0。
        """
        range_key = (range or "week").lower()
        days = RANGE_DAYS.get(range_key, 7)
        today = date.today()
        start_day = today - timedelta(days=days - 1)

        records = self.emotion_repo.list_between(
            getattr(user, "id"),
            datetime.combine(start_day, time.min),
            datetime.combine(today, time.max),
        )

        buckets: Dict[date, List[float]] = {}
        for record in records or []:
            moment = self._resolve_moment(record)
            if moment is None:
                continue
            day = moment.date()
            if day < start_day or day > today:
                continue
            buckets.setdefault(day, []).append(self._to_intensity(record))

        points = []
        # 注意：入参 range 遮蔽了内置 range，这里使用 _range 别名
        for offset in _range(days):
            day = start_day + timedelta(days=offset)
            values = buckets.get(day, [])
            avg = sum(values) / len(values) if values else 0.0
            points.append(
                EmotionTrendPoint(
                    date=day.isoformat(),
                    score=round(avg * 5, 1),
                    count=len(values),
                )
            )

        logger.info("情绪趋势统计完成: user=%s range=%s", getattr(user, "id", None), range_key)
        return EmotionTrendResult(range=range_key, points=points)

    # ---------- 分类占比 ----------
    def emotion_category(self, user) -> EmotionCategoryResult:
        """统计各情绪出现次数与占比。"""
        raw_stats = self.emotion_repo.category_stats(getattr(user, "id")) or []
        normalized: List[Tuple[str, int]] = []
        for row in raw_stats:
            if isinstance(row, (tuple, list)) and len(row) >= 2:
                name, count = row[0], row[1]
            elif isinstance(row, dict):
                name = row.get("emotion") or row.get("name") or "未知"
                count = row.get("count") or 0
            else:
                name, count = getattr(row, "emotion", "未知"), getattr(row, "count", 0)
            try:
                normalized.append((str(name), int(count or 0)))
            except (TypeError, ValueError):
                continue

        total = sum(count for _, count in normalized)
        items = [
            EmotionCategoryItem(
                emotion=name,
                count=count,
                percent=round(count / total * 100, 1) if total else 0.0,
            )
            for name, count in sorted(normalized, key=lambda item: item[1], reverse=True)
        ]
        return EmotionCategoryResult(items=items, total=total)

    # ---------- 内部工具 ----------
    @staticmethod
    def _resolve_moment(record) -> Optional[datetime]:
        """取出情绪发生时间，缺省回退到创建时间。"""
        moment = getattr(record, "recorded_at", None) or getattr(record, "created_at", None)
        return moment if isinstance(moment, datetime) else None

    @staticmethod
    def _to_intensity(record) -> float:
        """取出 0—1 的强度值，缺失时按 0.5 处理。"""
        try:
            value = float(getattr(record, "intensity", 0.5) or 0.5)
        except (TypeError, ValueError):
            return 0.5
        return max(0.0, min(1.0, value))
