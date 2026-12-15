"""v1 路由汇总：把所有子路由挂到 api_router，由 app.main 统一加上 /api/v1 前缀。"""

from fastapi import APIRouter

from app.api.v1.routes import (
    admin,
    auth,
    chat,
    conversations,
    diaries,
    emotions,
    favorites,
    knowledge,
    messages,
    reminders,
    resources,
    stats,
    users,
    voice,
)

api_router = APIRouter()

# 说明：/health 与 /api/v1/health 由 app.main 统一提供，避免重复注册。


# ---------- 用户端 ----------
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(conversations.router)
api_router.include_router(messages.router)
api_router.include_router(diaries.router)
api_router.include_router(emotions.router)
api_router.include_router(stats.router)
api_router.include_router(favorites.router)
api_router.include_router(reminders.router)
api_router.include_router(resources.router)

# ---------- AI 能力 ----------
api_router.include_router(chat.router)
api_router.include_router(voice.router)
api_router.include_router(knowledge.router)

# ---------- 管理端 ----------
api_router.include_router(admin.router)
