"""统一响应结构：成功与失败响应的构造函数。"""

from typing import Any, Optional

SUCCESS_CODE = 0
SUCCESS_MESSAGE = "success"


def success(data: Any = None, message: str = SUCCESS_MESSAGE) -> dict:
    """构造成功响应体。"""
    return {"code": SUCCESS_CODE, "message": message, "data": data}


def fail(code: int, message: str, data: Optional[Any] = None) -> dict:
    """构造失败响应体。"""
    return {"code": code, "message": message, "data": data}


def paginate(
    items: list,
    total: int,
    page: int = 1,
    page_size: int = 10,
    message: str = SUCCESS_MESSAGE,
) -> dict:
    """构造分页响应体，page 从 1 开始。"""
    return {
        "code": SUCCESS_CODE,
        "message": message,
        "data": {
            "list": items,
            "total": total,
            "page": page,
            "pageSize": page_size,
        },
    }
