"""全局配置：使用 pydantic-settings 从 .env 读取，所有字段均有默认值。

在没有 .env 文件的情况下服务依然可以启动（仅 AI 相关能力不可用）。
"""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """项目配置项。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ---------- 基础 ----------
    APP_NAME: str = "ai-emotion-companion"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    API_VERSION: str = "v1"

    # ---------- 日志 ----------
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"

    # ---------- 数据库 ----------
    # 默认 MySQL 8.0；测试环境可通过环境变量覆盖为 SQLite
    DATABASE_URL: str = (
        "mysql+pymysql://root:123456@127.0.0.1:3306/emotion_companion?charset=utf8mb4"
    )
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 10
    DB_POOL_RECYCLE: int = 3600

    # ---------- JWT ----------
    JWT_SECRET: str = "change-me-in-local-env"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7

    # ---------- 大模型（OpenAI 兼容） ----------
    MODEL_BASE_URL: str = "https://api.openai.com/v1"
    MODEL_API_KEY: str = ""
    MODEL_NAME: str = "gpt-4o-mini"
    MODEL_TIMEOUT_SECONDS: int = 60
    MODEL_MAX_RETRIES: int = 2
    MODEL_TEMPERATURE: float = 0.7

    # ---------- Embedding ----------
    EMBEDDING_BASE_URL: str = "https://api.openai.com/v1"
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # ---------- TTS ----------
    TTS_BASE_URL: str = ""
    TTS_API_KEY: str = ""
    TTS_VOICE: str = "zh-CN-female"

    # ---------- 文件 ----------
    UPLOAD_DIR: str = "uploads"
    KNOWLEDGE_RAW_DIR: str = "../database/knowledge/raw"
    KNOWLEDGE_PROCESSED_DIR: str = "../database/knowledge/processed"

    # ---------- CORS ----------
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # ---------- 初始化账号（仅供 scripts/seed_db.py 使用） ----------
    SEED_ADMIN_USERNAME: str = "admin"
    SEED_ADMIN_PASSWORD: str = "admin123456"

    @property
    def cors_origin_list(self) -> List[str]:
        """把逗号分隔的 CORS 配置转换成列表。"""
        return [item.strip() for item in self.CORS_ORIGINS.split(",") if item.strip()]

    @property
    def model_configured(self) -> bool:
        """是否已配置大模型密钥。"""
        return bool(self.MODEL_API_KEY)

    @property
    def embedding_configured(self) -> bool:
        """是否已配置 Embedding 密钥。"""
        return bool(self.EMBEDDING_API_KEY) or bool(self.MODEL_API_KEY)


@lru_cache
def get_settings() -> Settings:
    """返回全局唯一的配置实例。"""
    return Settings()


settings = get_settings()
