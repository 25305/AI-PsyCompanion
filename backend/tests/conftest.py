"""pytest 公共夹具：SQLite 测试库、TestClient 与登录态。

注意：``app.core.config.settings`` 与 ``app.db.session.engine`` 都是模块级单例，
在导入 app 包时就已经创建完成，因此数据库地址等环境变量必须在任何 app 导入之前设置。
"""

import os
import uuid
from pathlib import Path

# backend/tests/conftest.py -> backend/tests/_test.db
TEST_DB_FILE = Path(__file__).resolve().parent / "_test.db"

# ---------- 环境变量必须早于 app 导入 ----------
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{TEST_DB_FILE.as_posix()}"
# 关闭大模型与向量模型，保证情绪分析走关键词规则、知识库检索按关键词降级
os.environ["MODEL_API_KEY"] = ""
os.environ["EMBEDDING_API_KEY"] = ""
os.environ["JWT_SECRET"] = "test-only-secret"
os.environ["LOG_LEVEL"] = "WARNING"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.models  # noqa: E402,F401  # 导入即完成 SQLAlchemy 元数据注册
from app.core.security import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402

API_PREFIX = "/api/v1"
DEFAULT_PASSWORD = "Passw0rd123"


@pytest.fixture(scope="session", autouse=True)
def _test_database():
    """会话级：创建测试库表结构，结束后清理库文件。"""
    if TEST_DB_FILE.exists():
        TEST_DB_FILE.unlink()
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if TEST_DB_FILE.exists():
        TEST_DB_FILE.unlink()


@pytest.fixture(autouse=True)
def _clean_tables(_test_database):
    """函数级：每个用例结束后清空全部表，保证用例之间互不影响。"""
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


@pytest.fixture()
def db():
    """提供一个直连测试库的会话。"""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    """TestClient，并把 get_db 依赖覆盖到测试库会话。"""

    def _override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture()
def register_user(client):
    """返回“注册 + 登录”工厂，用于需要多个独立用户的用例。"""

    def _factory(password: str = DEFAULT_PASSWORD, role: str = "student") -> dict:
        username = f"stu_{uuid.uuid4().hex[:10]}"
        registered = client.post(
            f"{API_PREFIX}/auth/register",
            json={"username": username, "password": password, "role": role},
        )
        assert registered.status_code == 200, registered.text
        logged = client.post(
            f"{API_PREFIX}/auth/login", json={"username": username, "password": password}
        )
        assert logged.status_code == 200, logged.text
        data = logged.json()["data"]
        return {
            "username": username,
            "password": password,
            "token": data["token"],
            "user": data["user"],
            "headers": {"Authorization": f"Bearer {data['token']}"},
        }

    return _factory


@pytest.fixture()
def auth_headers(register_user):
    """普通学生登录态。"""
    return register_user()["headers"]


@pytest.fixture()
def admin_headers(client):
    """管理员登录态：先直接写入管理员账号，再走登录接口拿令牌。"""
    username = f"admin_{uuid.uuid4().hex[:8]}"
    session = SessionLocal()
    try:
        session.add(
            User(
                username=username,
                password_hash=hash_password(DEFAULT_PASSWORD),
                nickname="测试管理员",
                role="admin",
                status=1,
            )
        )
        session.commit()
    finally:
        session.close()

    logged = client.post(
        f"{API_PREFIX}/auth/login", json={"username": username, "password": DEFAULT_PASSWORD}
    )
    assert logged.status_code == 200, logged.text
    return {"Authorization": f"Bearer {logged.json()['data']['token']}"}
