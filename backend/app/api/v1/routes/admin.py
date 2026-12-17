"""管理端接口：咨询师、学生、资源、会话与情绪档案的运营管理。

整个路由统一挂 require_admin，非管理员访问直接返回 403。
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError
from app.core.response import paginate, success
from app.core.security import require_admin
from app.db.session import get_db
from app.schemas.conversation import ConversationOut
from app.schemas.message import MessageOut
from app.schemas.resource import ResourceCreate, ResourceOut, ResourceUpdate
from app.schemas.user import (
    CounselorCreate,
    CounselorOut,
    CounselorUpdate,
    UserOut,
    UserUpdate,
)
from app.services.conversation_service import ConversationService
from app.services.resource_service import ResourceService
from app.services.user_service import UserService

router = APIRouter(prefix="/admin", tags=["管理端"], dependencies=[Depends(require_admin)])


# ---------- 咨询师 ----------
@router.get("/counselors", summary="咨询师列表")
def list_counselors(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    keyword: str | None = Query(None, description="姓名/擅长领域关键字"),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询咨询师档案。"""
    items, total = UserService(db).list_counselors(page, page_size, keyword=keyword)
    data = [CounselorOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.post("/counselors", summary="新增咨询师")
def create_counselor(payload: CounselorCreate, db: Session = Depends(get_db)) -> dict:
    """同时创建登录账号与咨询师档案。"""
    counselor = UserService(db).create_counselor(payload.model_dump())
    return success(
        CounselorOut.model_validate(counselor).model_dump(by_alias=True), message="咨询师已创建"
    )


@router.put("/counselors/{counselor_id}", summary="更新咨询师")
def update_counselor(
    counselor_id: int, payload: CounselorUpdate, db: Session = Depends(get_db)
) -> dict:
    """更新咨询师档案的指定字段。"""
    counselor = UserService(db).update_counselor(
        counselor_id, payload.model_dump(exclude_unset=True)
    )
    return success(
        CounselorOut.model_validate(counselor).model_dump(by_alias=True), message="咨询师已更新"
    )


@router.delete("/counselors/{counselor_id}", summary="删除咨询师")
def delete_counselor(counselor_id: int, db: Session = Depends(get_db)) -> dict:
    """删除咨询师档案。"""
    UserService(db).delete_counselor(counselor_id)
    return success(message="咨询师已删除")


# ---------- 学生 ----------
@router.get("/students", summary="学生列表")
def list_students(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    keyword: str | None = Query(None, description="账号/昵称关键字"),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询学生账号。"""
    items, total = UserService(db).list_users(
        page, page_size, role="student", keyword=keyword
    )
    data = [UserOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.patch("/students/{user_id}/status", summary="启用/禁用学生账号")
def update_student_status(
    user_id: int, payload: UserUpdate, db: Session = Depends(get_db)
) -> dict:
    """把账号状态置为 1（正常）或 0（禁用）。"""
    if payload.status is None:
        raise BadRequestError("缺少 status 参数")
    user = UserService(db).set_status(user_id, payload.status)
    return success(UserOut.model_validate(user).model_dump(by_alias=True), message="状态已更新")


# ---------- 资源 ----------
@router.get("/resources", summary="资源列表（管理端）")
def list_resources(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    category: str | None = Query(None, description="分类筛选"),
    keyword: str | None = Query(None, description="标题关键字"),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询全部资源（含未上架）。"""
    items, total = ResourceService(db).admin_list(page, page_size, category=category, keyword=keyword)
    data = [ResourceOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.post("/resources", summary="新增资源")
def create_resource(payload: ResourceCreate, db: Session = Depends(get_db)) -> dict:
    """新增一条心理资源。"""
    resource = ResourceService(db).admin_create(payload.model_dump())
    return success(
        ResourceOut.model_validate(resource).model_dump(by_alias=True), message="资源已创建"
    )


@router.put("/resources/{resource_id}", summary="更新资源")
def update_resource(
    resource_id: int, payload: ResourceUpdate, db: Session = Depends(get_db)
) -> dict:
    """更新资源的指定字段。"""
    resource = ResourceService(db).admin_update(
        resource_id, payload.model_dump(exclude_unset=True)
    )
    return success(
        ResourceOut.model_validate(resource).model_dump(by_alias=True), message="资源已更新"
    )


@router.delete("/resources/{resource_id}", summary="删除资源")
def delete_resource(resource_id: int, db: Session = Depends(get_db)) -> dict:
    """删除一条资源。"""
    ResourceService(db).admin_delete(resource_id)
    return success(message="资源已删除")


# ---------- 会话与消息 ----------
@router.get("/conversations", summary="会话记录列表")
def list_conversations(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    keyword: str | None = Query(None, description="标题关键字"),
    db: Session = Depends(get_db),
) -> dict:
    """分页查询全平台的会话记录。"""
    items, total = ConversationService(db).admin_list(page, page_size, keyword=keyword)
    data = [ConversationOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


@router.get("/conversations/{conversation_id}/messages", summary="会话消息（管理端）")
def list_conversation_messages(
    conversation_id: int,
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize", description="每页条数"),
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """管理员查看指定会话的全部消息，用于风险回访。"""
    items, total = ConversationService(db).list_messages(
        current_user, conversation_id, page, page_size
    )
    data = [MessageOut.model_validate(item).model_dump(by_alias=True) for item in items]
    return paginate(data, total, page, page_size)


# ---------- 情绪档案 ----------
@router.get("/emotion-archive", summary="情绪档案列表")
def list_emotion_archive(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize", description="每页条数"),
    user_id: int | None = Query(None, alias="userId", description="按学生用户筛选"),
    start_date: datetime | None = Query(None, alias="startDate", description="起始时间"),
    end_date: datetime | None = Query(None, alias="endDate", description="结束时间"),
    db: Session = Depends(get_db),
) -> dict:
    """按用户与时间范围分页查询情绪记录。"""
    from app.models.emotion_record import EmotionRecord  # 延迟导入，避免与其他模块循环依赖

    conditions = []
    if user_id is not None:
        conditions.append(EmotionRecord.user_id == user_id)
    if start_date is not None:
        conditions.append(EmotionRecord.recorded_at >= start_date)
    if end_date is not None:
        conditions.append(EmotionRecord.recorded_at <= end_date)

    total = (
        db.scalar(select(func.count()).select_from(EmotionRecord).where(*conditions)) or 0
    )
    rows = db.scalars(
        select(EmotionRecord)
        .where(*conditions)
        .order_by(EmotionRecord.recorded_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    data = [
        {
            "id": row.id,
            "userId": row.user_id,
            "diaryId": row.diary_id,
            "conversationId": row.conversation_id,
            "messageId": row.message_id,
            "emotion": row.emotion,
            "intensity": row.intensity,
            "stressSource": row.stress_source,
            "supportNeed": row.support_need,
            "source": row.source,
            "recordedAt": row.recorded_at.isoformat() if row.recorded_at else None,
        }
        for row in rows
    ]
    return paginate(data, total, page, page_size)


# ---------- 数据看板 ----------
@router.get("/dashboard", summary="运营概览统计")
def dashboard(db: Session = Depends(get_db)) -> dict:
    """返回用户、会话、日记与高风险消息的汇总数量。"""
    from app.models.conversation import Conversation
    from app.models.emotion_diary import EmotionDiary
    from app.models.emotion_record import EmotionRecord
    from app.models.message import Message
    from app.models.user import User

    def _count(model, *conditions) -> int:
        return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0

    return success(
        {
            "totalUsers": _count(User),
            "totalStudents": _count(User, User.role == "student"),
            "totalCounselors": _count(User, User.role == "counselor"),
            "totalConversations": _count(Conversation),
            "totalMessages": _count(Message),
            "totalDiaries": _count(EmotionDiary),
            "totalEmotionRecords": _count(EmotionRecord),
            # 风险会话：AI 判定为 high / critical 的消息数
            "riskCount": _count(Message, Message.risk_level.in_(("high", "critical"))),
        }
    )
