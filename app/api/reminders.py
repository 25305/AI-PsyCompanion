"""日程提醒接口(任务 3-06):创建、查询、修改、删除。"""
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from ..core.deps import PageQuery, get_current_user, page_params
from ..core.errors import bad_request, not_found
from ..database import get_db
from ..models import Reminder, User
from ..schemas.common import dt_str, ok, page_data

router = APIRouter(prefix="/reminders", tags=["提醒"])

REPEAT_TYPES = ("none", "daily", "weekly")

DATETIME_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M")


class ReminderCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    remind_at: str = Field(description="提醒时间,格式 YYYY-MM-DD HH:MM:SS")
    repeat_type: str = Field(default="none")


class ReminderUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    remind_at: str | None = None
    repeat_type: str | None = None
    status: int | None = Field(default=None, ge=0, le=1)


def parse_remind_at(s: str) -> datetime:
    for fmt in DATETIME_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise bad_request("remind_at 格式应为 YYYY-MM-DD HH:MM:SS")


def get_owned_reminder(db: DbSession, reminder_id: int, user: User) -> Reminder:
    r = db.get(Reminder, reminder_id)
    if r is None or r.user_id != user.id:
        raise not_found("提醒不存在")
    return r


def reminder_out(r: Reminder) -> dict:
    return {
        "id": r.id,
        "title": r.title,
        "remind_at": dt_str(r.remind_at),
        "repeat_type": r.repeat_type,
        "status": r.status,
        "created_at": dt_str(r.created_at),
    }


@router.post("", summary="创建提醒")
def create_reminder(
    body: ReminderCreate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    if body.repeat_type not in REPEAT_TYPES:
        raise bad_request("repeat_type 只能是 none、daily 或 weekly")
    if not body.title.strip():
        raise bad_request("提醒标题不能为空")
    r = Reminder(
        user_id=user.id,
        title=body.title.strip(),
        remind_at=parse_remind_at(body.remind_at),
        repeat_type=body.repeat_type,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return ok(reminder_out(r), "创建成功")


@router.get("", summary="提醒列表")
def list_reminders(
    status: int | None = None,
    query: PageQuery = Depends(page_params),
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    stmt = select(Reminder).where(Reminder.user_id == user.id)
    if status is not None:
        stmt = stmt.where(Reminder.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Reminder.remind_at.asc()).offset(query.offset).limit(query.page_size)).all()
    return ok(page_data(total or 0, [reminder_out(r) for r in rows], query.page, query.page_size))


@router.put("/{reminder_id}", summary="修改提醒(含完成/取消)")
def update_reminder(
    reminder_id: int,
    body: ReminderUpdate,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    r = get_owned_reminder(db, reminder_id, user)
    if body.title is not None:
        r.title = body.title.strip()
    if body.remind_at is not None:
        r.remind_at = parse_remind_at(body.remind_at)
    if body.repeat_type is not None:
        if body.repeat_type not in REPEAT_TYPES:
            raise bad_request("repeat_type 只能是 none、daily 或 weekly")
        r.repeat_type = body.repeat_type
    if body.status is not None:
        r.status = body.status
    db.commit()
    db.refresh(r)
    return ok(reminder_out(r), "修改成功")


@router.delete("/{reminder_id}", summary="删除提醒")
def delete_reminder(
    reminder_id: int,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    r = get_owned_reminder(db, reminder_id, user)
    db.delete(r)
    db.commit()
    return ok(message="删除成功")
