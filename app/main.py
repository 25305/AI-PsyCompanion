"""FastAPI 应用入口:注册路由、统一异常处理与 CORS。"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import auth, chat, diaries, favorites, knowledge, reminders, resources, sessions, stats, users
from .core.errors import BizError

logger = logging.getLogger("psy_assistant")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时加载知识库检索索引。"""
    from .database import SessionLocal
    from .rag.index import knowledge_index

    db = SessionLocal()
    try:
        n = knowledge_index.reload(db)
        logger.info("知识库索引加载完成,切片数 %d", n)
    finally:
        db.close()
    yield


app = FastAPI(
    title="AI 心理咨询与情感陪伴助手",
    description="综合实训项目后端接口(任务书 3-01 ~ 3-10)",
    version="1.0.0",
    lifespan=lifespan,
)

# 开发环境放开跨域,便于前端联调
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(BizError)
async def biz_error_handler(request: Request, exc: BizError):
    return JSONResponse(
        status_code=exc.http_status,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    loc = ".".join(str(x) for x in first.get("loc", []) if x not in ("body", "query", "path"))
    msg = first.get("msg", "请求参数错误")
    detail = f"{loc}: {msg}" if loc else msg
    return JSONResponse(
        status_code=400,
        content={"code": 40001, "message": f"参数校验失败({detail})", "data": None},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    # 兜底:记录详细日志,对外只返回明确错误码,不泄露内部信息
    logger.exception("unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"code": 50001, "message": "服务器内部错误", "data": None},
    )


@app.get("/", tags=["health"])
async def root():
    return {"code": 0, "message": "AI 心理咨询与情感陪伴助手后端运行中", "data": {"docs": "/docs"}}


@app.get("/api/v1/health", tags=["health"])
async def health():
    return {"code": 0, "message": "success", "data": {"status": "up"}}


API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(sessions.router, prefix=API_PREFIX)
app.include_router(diaries.router, prefix=API_PREFIX)
app.include_router(stats.router, prefix=API_PREFIX)
app.include_router(favorites.router, prefix=API_PREFIX)
app.include_router(reminders.router, prefix=API_PREFIX)
app.include_router(resources.router, prefix=API_PREFIX)
app.include_router(knowledge.router, prefix=API_PREFIX)
app.include_router(chat.router, prefix=API_PREFIX)
