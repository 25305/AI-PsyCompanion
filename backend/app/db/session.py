"""数据库引擎与会话管理。"""

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


def _build_engine():
    """根据 DATABASE_URL 创建引擎，兼容 MySQL 与测试用 SQLite。"""
    url = settings.DATABASE_URL
    kwargs: dict = {"echo": settings.DB_ECHO, "future": True, "pool_pre_ping": True}

    if url.startswith("sqlite"):
        # SQLite 不支持连接池参数，且需要关闭线程检查以便 TestClient 使用
        kwargs.pop("pool_pre_ping", None)
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_size"] = settings.DB_POOL_SIZE
        kwargs["pool_recycle"] = settings.DB_POOL_RECYCLE

    return create_engine(url, **kwargs)


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖：提供一个请求级别的数据库会话。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def session_scope() -> Session:
    """脚本中使用的会话（调用方负责 commit / close）。"""
    return SessionLocal()
