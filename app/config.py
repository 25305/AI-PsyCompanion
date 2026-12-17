"""全局配置:读取项目根目录 .env 文件。"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 数据库
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "psy_assistant"

    # JWT
    jwt_secret: str = "dev-secret"
    jwt_expire_minutes: int = 10080  # 7 天

    # LLM(OpenAI 兼容接口,留空使用内置离线模式)
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""

    # Embedding(OpenAI 兼容接口,留空使用内置离线哈希向量)
    embed_base_url: str = ""
    embed_api_key: str = ""
    embed_model: str = ""

    # 检索参数(阈值 0.42:评测集 32 问全命中、无关提问正确兜底)
    search_top_k: int = 5
    search_threshold: float = 0.42
    search_bm25_weight: float = 0.6
    search_vector_weight: float = 0.4

    # 知识库上传限制
    upload_max_size_mb: int = 2


settings = Settings()
