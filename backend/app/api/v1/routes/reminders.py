"""提醒接口：创建心理练习提醒、查看列表、标记完成与删除。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.reminder import ReminderCreate, ReminderOut
from app.services.reminder_service import ReminderService

router = APIRouter(prefix="/reminders", tags=["提醒"])


@router.get("", summary="我的提醒列表")
def list_reminders(
    status: str | None = Query(None, description="状态筛选：pending/done"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """查询当前用户的提醒（按提醒时间排序）。"""
    items = ReminderService(db).list(current_user, status=status)
    return success([ReminderOut.model_validate(item).model_dump(by_alias=True) for item in items])


@router.post("", summary="创建提醒")
def create_reminder(
    payload: ReminderCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """创建一个练习或记录提醒。"""
    reminder = ReminderService(db).create(current_user, payload)
    return success(ReminderOut.model_validate(reminder).model_dump(by_alias=True), message="提醒已创建")


@router.patch("/{reminder_id}/done", summary="标记提醒完成")
def mark_reminder_done(
    reminder_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """把提醒状态置为已完成。"""
    reminder = ReminderService(db).mark_done(current_user, reminder_id)
    return success(ReminderOut.model_validate(reminder).model_dump(by_alias=True), message="已完成")


@router.delete("/{reminder_id}", summary="删除提醒")
def delete_reminder(
    reminder_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """删除一条提醒。"""
    ReminderService(db).delete(current_user, reminder_id)
    return success(message="提醒已删除")
