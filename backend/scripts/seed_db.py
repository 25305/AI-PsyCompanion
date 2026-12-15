"""写入初始账号、咨询师档案、心理资源与知识文档。

用法（在 backend 目录下）：
    python -m scripts.seed_db

可重复执行：用户按 username 判重，咨询师按 user_id 判重，
资源按标题判重，知识文档按 source 判重。
"""

import sys
from pathlib import Path

# 保证直接运行 python scripts/seed_db.py 时也能找到 app 包
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.counselor import Counselor  # noqa: E402
from app.models.knowledge_document import KnowledgeDocument  # noqa: E402
from app.models.resource import Resource  # noqa: E402
from app.models.user import User  # noqa: E402

# 演示账号统一密码（仅本地开发使用）
DEFAULT_PASSWORD = "123456"

COUNSELORS = [
    {
        "username": "counselor01",
        "nickname": "林老师",
        "gender": 2,
        "age": 35,
        "profile": {
            "real_name": "林老师",
            "title": "国家二级心理咨询师",
            "specialty": "考试焦虑、人际交往、情绪调节",
            "introduction": "从业 8 年，擅长认知行为疗法，风格温和稳定。",
            "available_time": "周一至周五 14:00-18:00",
        },
    },
    {
        "username": "counselor02",
        "nickname": "陈老师",
        "gender": 1,
        "age": 41,
        "profile": {
            "real_name": "陈老师",
            "title": "心理健康教育讲师",
            "specialty": "压力管理、睡眠困扰、自我认同",
            "introduction": "高校心理健康中心专职教师，擅长正念与放松训练指导。",
            "available_time": "周二、周四 09:00-12:00",
        },
    },
]

STUDENTS = [
    {"username": "student01", "nickname": "小夏", "gender": 2, "age": 20},
    {"username": "student02", "nickname": "小舟", "gender": 1, "age": 22},
    {"username": "student03", "nickname": "小满", "gender": 2, "age": 19},
]

RESOURCES = [
    {
        "title": "考前焦虑的五种自我调节方法",
        "category": "情绪调节",
        "type": "article",
        "summary": "从呼吸、认知重评到行为激活，帮助你缓解考前紧张。",
        "content": "4-7-8 呼吸法、认知重评、任务分解、身体放松与睡眠保障。",
        "tags": "焦虑,考试,呼吸法",
    },
    {
        "title": "三分钟呼吸空间练习",
        "category": "压力管理",
        "type": "audio",
        "summary": "正念减压中的经典短练习，随时随地可用。",
        "content": "觉察想法与感受、聚焦呼吸、扩展到全身。",
        "duration": 180,
        "tags": "正念,呼吸,放松",
    },
    {
        "title": "如何与室友沟通生活习惯差异",
        "category": "人际关系",
        "type": "article",
        "summary": "用「我信息」表达需求，减少冲突升级。",
        "content": "描述事实、表达感受、提出请求、共同约定。",
        "tags": "沟通,宿舍,冲突",
    },
    {
        "title": "改善睡眠的睡前 routine",
        "category": "睡眠改善",
        "type": "article",
        "summary": "建立稳定的睡前程序，帮助身体进入休息状态。",
        "content": "调暗灯光、写下待办、腹式呼吸，睡不着先离开床。",
        "tags": "睡眠,作息,睡前",
    },
    {
        "title": "当身边同学出现危机信号时该怎么做",
        "category": "危机干预",
        "type": "article",
        "summary": "识别求助信号，及时转介专业人员。",
        "content": "认真倾听、不评判、不保密承诺，陪同联系辅导员或心理中心。",
        "tags": "危机,求助,转介",
    },
    {
        "title": "每天十分钟自我关怀练习",
        "category": "自我成长",
        "type": "exercise",
        "summary": "用自我关怀日记培养稳定的内在支持。",
        "content": "每天睡前回答三个关于自我关怀的问题并记录。",
        "duration": 600,
        "tags": "自我关怀,日记,情绪",
    },
]

KNOWLEDGE_DOCUMENTS = [
    {
        "title": "认知行为疗法基础科普",
        "source": "knowledge/raw/cbt_basics.md",
        "category": "cbt",
    },
    {
        "title": "大学生常见压力与应对",
        "source": "knowledge/raw/stress_guide.md",
        "category": "general",
    },
    {
        "title": "心理危机识别与转介指南",
        "source": "knowledge/raw/crisis_guide.md",
        "category": "crisis",
    },
]


def _get_or_create_user(
    db: Session,
    username: str,
    password: str,
    role: str,
    nickname: str,
    gender: int = 0,
    age: int | None = None,
) -> User:
    """按 username 查用户，不存在则创建。"""
    user = db.scalar(select(User).where(User.username == username))
    if user is not None:
        return user

    user = User(
        username=username,
        password_hash=hash_password(password),
        role=role,
        nickname=nickname,
        gender=gender,
        age=age,
        status=1,
    )
    db.add(user)
    db.flush()
    return user


def _seed_users(db: Session) -> None:
    """写入管理员、咨询师与学生账号及其咨询师档案。"""
    _get_or_create_user(
        db,
        settings.SEED_ADMIN_USERNAME,
        settings.SEED_ADMIN_PASSWORD,
        role="admin",
        nickname="系统管理员",
    )

    for item in COUNSELORS:
        user = _get_or_create_user(
            db,
            item["username"],
            DEFAULT_PASSWORD,
            role="counselor",
            nickname=item["nickname"],
            gender=item["gender"],
            age=item["age"],
        )
        profile = db.scalar(select(Counselor).where(Counselor.user_id == user.id))
        if profile is None:
            db.add(Counselor(user_id=user.id, status=1, **item["profile"]))

    for item in STUDENTS:
        _get_or_create_user(
            db,
            item["username"],
            DEFAULT_PASSWORD,
            role="student",
            nickname=item["nickname"],
            gender=item["gender"],
            age=item["age"],
        )


def _seed_resources(db: Session) -> None:
    """按标题判重写入心理资源。"""
    for item in RESOURCES:
        exists = db.scalar(select(Resource).where(Resource.title == item["title"]))
        if exists is None:
            db.add(Resource(status=1, **item))


def _seed_knowledge_documents(db: Session) -> None:
    """按 source 判重登记知识文档（切片由重建索引脚本生成）。"""
    for item in KNOWLEDGE_DOCUMENTS:
        exists = db.scalar(
            select(KnowledgeDocument).where(KnowledgeDocument.source == item["source"])
        )
        if exists is None:
            db.add(KnowledgeDocument(status="ready", **item))


def main() -> None:
    db = SessionLocal()
    try:
        _seed_users(db)
        _seed_resources(db)
        _seed_knowledge_documents(db)
        db.commit()

        counts = {
            "users": db.scalar(select(func.count()).select_from(User)) or 0,
            "counselors": db.scalar(select(func.count()).select_from(Counselor)) or 0,
            "resources": db.scalar(select(func.count()).select_from(Resource)) or 0,
            "knowledge_documents": (
                db.scalar(select(func.count()).select_from(KnowledgeDocument)) or 0
            ),
        }
        print("种子数据写入完成：")
        for key, value in counts.items():
            print(f"  {key}: {value}")
        print(
            f"管理员账号：{settings.SEED_ADMIN_USERNAME} / {settings.SEED_ADMIN_PASSWORD}；"
            f"其余演示账号密码：{DEFAULT_PASSWORD}"
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
