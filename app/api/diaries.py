"""情绪日记与情绪记录接口(任务 3-05 上半部分)。

- 日记增删改查、按时间与情绪筛选
- 快速情绪记录
"""
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from ..core.deps import PageQuery, get_current_user, page_params
from ..core.errors import bad_request, not_found
from ..database import get_db
from ..models import MOOD_TYPES, MoodDiary, MoodRecord, User
from ..models.base import now_cn
from ..schemas.common import dt_str, ok, page_data, parse_date

router = APIRouter(tags=["情绪日记"])


class DiaryCreate(BaseModel):
    title: str = Field(default="", max_length=100)
    content: str = Field(min_length=1, max_length=5000)
    mood_type: str
    mood_intensity: int = Field(ge=1, le=10, description="情绪强度 1-10")
    weather: str | None = Field(default=None, max_length=20)


class DiaryUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=100)
    content: str | None = Field(default=None, min_length=1, max_length=5000)
    mood_type: str | None = None
    mood_intensity: int | None = Field(default=None, ge=1, le=10)
    weather: str | None = Field(default=None, max_length=20)


class MoodRecordCreate(BaseModel):
    mood_type: str
    mood_intensity: int = Field(ge=1, le=10)
    note: str = Field(default="", max_length=255)
    recorded_at: datetime | None = None


def check_mood(mood_type: str) -> None:
    if mood_type not in MOOD_TYPES:
        raise bad_request(f"mood_type 只能是 {', '.join(MOOD_TYPES)} 之一")


def get_owned_diary(db: DbSession, diary_id: int, user: User) -> MoodDiary:
    d = db.get(MoodDiary, diary_id)
    if d is None or d.user_id != user.id:
        raise not_found("日记不存在")
    return d


def diary_out(d: MoodDiary) -> dict:
    return {
        "id": d.id,
        "title": d.title,
        "content": d.content,
        "mood_type": d.mood_type,
        "mood_intensity": d.mood_intensity,
        "weather": d.weather,
        "created_at": dt_str(d.created_at),
        "updated_at": dt_str(d.updated_at),
    }


def record_out(r: MoodRecord) -> dict:
    return {
        "id": r.id,
        "mood_type": r.mood_type,
        "mood_intensity": r.mood_intensity,
        "note": r.note,
        "recorded_at": dt_str(r.recorded_at),
        "created_at": dt_str(r.created_at),
    }


@router.post("/diaries", summary="写情绪日记")
def create_diary(
    body: DiaryCreate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    check_mood(body.mood_type)
    if not body.content.strip():
        raise bad_request("日记内容不能为空")
    d = MoodDiary(
        user_id=user.id,
        title=body.title.strip(),
        content=body.content.strip(),
        mood_type=body.mood_type,
        mood_intensity=body.mood_intensity,
        weather=body.weather,
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    return ok(diary_out(d), "保存成功")


@router.get("/diaries", summary="日记列表(按时间与情绪筛选)")
def list_diaries(
    start_date: str | None = Query(default=None, description="开始日期 YYYY-MM-DD(含)"),
    end_date: str | None = Query(default=None, description="结束日期 YYYY-MM-DD(含)"),
    mood_type: str | None = None,
    query: PageQuery = Depends(page_params),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    try:
        start = parse_date(start_date) if start_date else None
        end = parse_date(end_date, end=True) if end_date else None
    except ValueError:
        raise bad_request("日期格式应为 YYYY-MM-DD")
    stmt = select(MoodDiary).where(MoodDiary.user_id == user.id)
    if start is not None:
        stmt = stmt.where(MoodDiary.created_at >= start)
    if end is not None:
        stmt = stmt.where(MoodDiary.created_at <= end)
    if mood_type is not None:
        check_mood(mood_type)
        stmt = stmt.where(MoodDiary.mood_type == mood_type)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(MoodDiary.created_at.desc(), MoodDiary.id.desc()).offset(query.offset).limit(query.page_size)
    ).all()
    return ok(page_data(total or 0, [diary_out(d) for d in rows], query.page, query.page_size))


@router.get("/diaries/{diary_id}", summary="日记详情")
def get_diary(
    diary_id: int,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    return ok(diary_out(get_owned_diary(db, diary_id, user)))


@router.put("/diaries/{diary_id}", summary="修改日记")
def update_diary(
    diary_id: int,
    body: DiaryUpdate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    d = get_owned_diary(db, diary_id, user)
    if body.title is not None:
        d.title = body.title.strip()
    if body.content is not None:
        if not body.content.strip():
            raise bad_request("日记内容不能为空")
        d.content = body.content.strip()
    if body.mood_type is not None:
        check_mood(body.mood_type)
        d.mood_type = body.mood_type
    if body.mood_intensity is not None:
        d.mood_intensity = body.mood_intensity
    if body.weather is not None:
        d.weather = body.weather
    db.commit()
    db.refresh(d)
    return ok(diary_out(d), "修改成功")


@router.delete("/diaries/{diary_id}", summary="删除日记")
def delete_diary(
    diary_id: int,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    d = get_owned_diary(db, diary_id, user)
    db.delete(d)
    db.commit()
    return ok(message="删除成功")


@router.post("/mood-records", summary="快速情绪记录")
def create_mood_record(
    body: MoodRecordCreate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    check_mood(body.mood_type)
    if body.recorded_at is not None:
        recorded_at = body.recorded_at.replace(tzinfo=None) if body.recorded_at.tzinfo else body.recorded_at
    else:
        recorded_at = now_cn()
    r = MoodRecord(
        user_id=user.id,
        mood_type=body.mood_type,
        mood_intensity=body.mood_intensity,
        note=body.note.strip(),
        recorded_at=recorded_at,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return ok(record_out(r), "记录成功")


@router.get("/mood-records", summary="情绪记录查询(按时间筛选)")
def list_mood_records(
    start_date: str | None = Query(default=None, description="开始日期 YYYY-MM-DD(含)"),
    end_date: str | None = Query(default=None, description="结束日期 YYYY-MM-DD(含)"),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    try:
        start = parse_date(start_date) if start_date else None
        end = parse_date(end_date, end=True) if end_date else None
    except ValueError:
        raise bad_request("日期格式应为 YYYY-MM-DD")
    stmt = select(MoodRecord).where(MoodRecord.user_id == user.id)
    if start is not None:
        stmt = stmt.where(MoodRecord.recorded_at >= start)
    if end is not None:
        stmt = stmt.where(MoodRecord.recorded_at <= end)
    rows = db.scalars(stmt.order_by(MoodRecord.recorded_at.desc())).all()
    return ok([record_out(r) for r in rows])
