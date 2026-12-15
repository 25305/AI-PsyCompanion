"""FastAPI 应用入口。

启动方式（在 backend 目录下）：
    uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
"""

import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, setup_logging

setup_logging()
logger = get_logger("app.main")

app = FastAPI(
    title="AI 心理咨询与情感陪伴助手",
    description="面向高校学生的 AI 心理陪伴、情绪记录与心理资源服务",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------- 跨域 ----------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- 请求日志中间件（不记录请求体，避免泄露对话内容） ----------
@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    cost_ms = (time.perf_counter() - started) * 1000
    logger.info(
        "%s %s -> %s (%.1fms)", request.method, request.url.path, response.status_code, cost_ms
    )
    response.headers["X-Process-Time-Ms"] = f"{cost_ms:.1f}"
    return response


# ---------- 全局异常处理 ----------
register_exception_handlers(app)

# ---------- 路由 ----------
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["健康检查"], summary="服务健康检查")
async def health() -> dict:
    """根路径健康检查。"""
    return {"status": "ok", "service": "ai-emotion-companion"}


@app.get(f"{settings.API_V1_PREFIX}/health", tags=["健康检查"], summary="v1 健康检查")
async def health_v1() -> dict:
    """带版本前缀的健康检查。"""
    return {"status": "ok", "service": "ai-emotion-companion"}


@app.get("/", include_in_schema=False)
async def root() -> dict:
    return {"service": "ai-emotion-companion", "docs": "/docs"}
