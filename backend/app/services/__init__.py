"""业务服务层。

约定：
1. 每个 Service 通过 ``__init__(self, db: Session)`` 注入数据库会话；
2. 事务边界收敛在 Service 内部：写操作成功后 commit，异常时 rollback 并抛业务异常；
3. 本模块只提供跨 Service 复用的轻量工具函数，不导入具体 Service，避免循环依赖。
"""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Set, Tuple

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.logging import get_logger

logger = get_logger("app.services")


def commit_or_raise(db: Session, message: str = "数据保存失败") -> None:
    """提交事务；失败时回滚并转换为业务异常。"""
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("提交事务失败: %s", exc)
        raise AppException(message) from exc


def normalize_page(result: Any) -> Tuple[list, int]:
    """统一仓储分页返回值。

    仓储层可能返回 ``(items, total)``，也可能只返回 items 列表，
    这里做一次兼容，避免各 Service 重复判断。
    """
    if isinstance(result, tuple) and len(result) == 2:
        items, total = result
        return list(items or []), int(total or 0)
    items = list(result or [])
    return items, len(items)


def model_column_keys(model_cls: Any) -> Set[str]:
    """返回 ORM / Pydantic 模型可接受的字段名集合。"""
    mapper = getattr(model_cls, "__mapper__", None)
    if mapper is not None:
        return {column.key for column in mapper.columns}
    fields = getattr(model_cls, "model_fields", None)
    if fields:
        return set(fields)
    return set()


def filter_payload(model_cls: Any, data: dict) -> dict:
    """按模型字段裁剪字典，忽略模型不存在的键。"""
    keys = model_column_keys(model_cls)
    if not keys:
        return dict(data or {})
    return {key: value for key, value in (data or {}).items() if key in keys}


def build_model(model_cls: Any, data: dict) -> Any:
    """用字典构造 ORM / Pydantic 模型实例（多余键自动忽略）。"""
    return model_cls(**filter_payload(model_cls, data))


def fit_model(model_cls: Any, data: dict) -> Any:
    """按目标 Pydantic 模型的实际字段裁剪数据后实例化。"""
    fields = getattr(model_cls, "model_fields", None)
    payload = {k: v for k, v in data.items() if k in fields} if fields else dict(data)
    return model_cls(**payload)


def run_sync(coro: Any) -> Any:
    """在同步函数中执行协程。

    - 当前线程没有事件循环：直接 ``asyncio.run``；
    - 已处于事件循环中（FastAPI 异步路由）：放到独立线程执行，避免 "循环已运行" 报错。
    TODO: 生产环境可改为全链路异步，去掉该桥接函数。
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


__all__ = [
    "build_model",
    "commit_or_raise",
    "filter_payload",
    "fit_model",
    "model_column_keys",
    "normalize_page",
    "run_sync",
]
