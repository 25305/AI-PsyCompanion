"""情绪统计接口(任务 3-05 下半部分):按周/月聚合情绪强度与类别,供趋势图使用。"""
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from ..core.deps import get_current_user
from ..core.errors import bad_request
from ..database import get_db
from ..models import MOOD_TYPES, MoodDiary, MoodRecord, User
from ..schemas.common import ok

router = APIRouter(prefix="/stats", tags=["情绪统计"])


def _bucket_keys(start: datetime, end: datetime, unit: str) -> list[tuple[str, str]]:
    """生成 [start, end] 之间的全部桶(按时间升序),返回 [(key, 起始日期字符串)]。"""
    keys: list[tuple[str, str]] = []
    cur = start
    if unit == "week":
        cur = cur - timedelta(days=cur.weekday())  # 对齐到周一
        while cur <= end:
            iso = cur.isocalendar()
            keys.append((f"{iso[0]}-W{iso[1]:02d}", cur.strftime("%Y-%m-%d")))
            cur += timedelta(weeks=1)
    else:  # month
        cur = cur.replace(day=1)
        while cur <= end:
            keys.append((cur.strftime("%Y-%m"), cur.strftime("%Y-%m-01")))
            cur = (cur.replace(day=28) + timedelta(days=5)).replace(day=1)
    return keys


def _aggregate(db: DbSession, user: User, unit: str, buckets: int) -> dict:
    now = datetime.now()
    if unit == "week":
        range_start = now - timedelta(weeks=buckets)
    else:
        # 往前推 buckets 个月
        y, m = now.year, now.month - buckets
        y += m // 12
        m = m % 12 or 12
        range_start = datetime(y, m, 1)

    diaries = db.scalars(
        select(MoodDiary).where(MoodDiary.user_id == user.id, MoodDiary.created_at >= range_start)
    ).all()
    records = db.scalars(
        select(MoodRecord).where(MoodRecord.user_id == user.id, MoodRecord.recorded_at >= range_start)
    ).all()

    data: dict[str, dict] = {}
    for key, start_str in _bucket_keys(range_start, now, unit):
        data[key] = {
            "key": key,
            "start": start_str,
            "intensity_sum": 0,
            "count": 0,
            "mood_distribution": {t: 0 for t in MOOD_TYPES},
        }

    def add(t: datetime, mood_type: str, intensity: int) -> None:
        if unit == "week":
            iso = t.isocalendar()
            key = f"{iso[0]}-W{iso[1]:02d}"
        else:
            key = t.strftime("%Y-%m")
        if key not in data:
            return
        data[key]["intensity_sum"] += intensity
        data[key]["count"] += 1
        data[key]["mood_distribution"][mood_type] += 1

    for d in diaries:
        add(d.created_at, d.mood_type, d.mood_intensity)
    for r in records:
        add(r.recorded_at, r.mood_type, r.mood_intensity)

    out = []
    for key in sorted(data.keys()):
        b = data[key]
        out.append(
            {
                "key": b["key"],
                "start": b["start"],
                "avg_intensity": round(b["intensity_sum"] / b["count"], 2) if b["count"] else 0.0,
                "count": b["count"],
                "mood_distribution": b["mood_distribution"],
            }
        )
    return {"unit": unit, "buckets": out}


@router.get("/weekly", summary="按周聚合情绪统计")
def weekly_stats(
    weeks: int = Query(default=4, ge=1, le=52),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    return ok(_aggregate(db, user, "week", weeks))


@router.get("/monthly", summary="按月聚合情绪统计")
def monthly_stats(
    months: int = Query(default=6, ge=1, le=36),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    if months < 1:
        raise bad_request("months 至少为 1")
    return ok(_aggregate(db, user, "month", months))
