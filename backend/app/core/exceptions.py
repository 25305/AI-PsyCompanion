"""业务异常定义与全局异常处理器。

所有异常最终都转换为 ``{"code": 非0, "message": "...", "data": null}`` 结构返回。
"""

import logging
from typing import Any, Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app.exception")


class AppException(Exception):
    """业务异常基类。"""

    code: int = 50000
    http_status: int = status.HTTP_400_BAD_REQUEST
    message: str = "服务异常"

    def __init__(self, message: Optional[str] = None, data: Any = None) -> None:
        self.message = message or self.__class__.message
        self.data = data
        super().__init__(self.message)

    def to_dict(self) -> dict:
        return {"code": self.code, "message": self.message, "data": self.data}


class BadRequestError(AppException):
    """参数异常。"""

    code = 40001
    http_status = status.HTTP_400_BAD_REQUEST
    message = "请求参数不合法"


class AuthError(AppException):
    """鉴权异常：未登录或凭证失效。"""

    code = 40101
    http_status = status.HTTP_401_UNAUTHORIZED
    message = "未登录或登录状态已失效"


class PermissionDeniedError(AppException):
    """权限不足。"""

    code = 40301
    http_status = status.HTTP_403_FORBIDDEN
    message = "没有权限执行该操作"


class NotFoundError(AppException):
    """资源不存在。"""

    code = 40401
    http_status = status.HTTP_404_NOT_FOUND
    message = "资源不存在"


class ConflictError(AppException):
    """资源冲突（如用户名重复）。"""

    code = 40901
    http_status = status.HTTP_409_CONFLICT
    message = "资源已存在"


class ModelNotConfiguredError(AppException):
    """大模型 / TTS / Embedding 服务未配置。"""

    code = 50002
    http_status = status.HTTP_503_SERVICE_UNAVAILABLE
    message = "AI 服务未配置，请先在 .env 中填写密钥"


def register_exception_handlers(app: FastAPI) -> None:
    """把异常处理器注册到 FastAPI 实例。"""

    @app.exception_handler(AppException)
    async def _app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        logger.warning("业务异常: %s %s -> %s", request.method, request.url.path, exc.message)
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        logger.warning("参数校验失败: %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "code": 40001,
                "message": "请求参数校验失败",
                "data": {"errors": exc.errors()},
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code * 100, "message": str(exc.detail), "data": None},
        )

    @app.exception_handler(Exception)
    async def _unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("未捕获异常: %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"code": 50001, "message": "服务器内部错误", "data": None},
        )
