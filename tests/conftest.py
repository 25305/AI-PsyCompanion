"""pytest 全局夹具。

测试使用独立数据库 psy_assistant_test:会话开始时重建(清表 + 种子 + 知识库入库),
避免污染开发库,也保证断言数据确定。必须在导入 app 前设置 DB_NAME。
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["DB_NAME"] = "psy_assistant_test"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.database import Base, SessionLocal, engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.rag.index import knowledge_index  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SKIP_PREFIXES = ("CREATE DATABASE", "USE ", "SET ")


def _iter_statements(path: Path):
    from scripts.run_sql import split_statements

    sql = path.read_text(encoding="utf-8")
    for stmt in split_statements(sql):
        head = stmt.lstrip().upper()
        if head.startswith(SKIP_PREFIXES):
            continue
        # 转义冒号,避免 SQLAlchemy 把中文冒号后的文字当作绑定参数
        yield stmt.replace(":", "\\:")


@pytest.fixture(scope="session", autouse=True)
def test_database():
    """重建测试库:建表 → 清空 → 种子数据 → 知识库入库 → 加载索引。"""
    import pymysql

    from app.config import settings

    # 1. 创建测试数据库
    conn = pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CREATE DATABASE IF NOT EXISTS psy_assistant_test "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
    finally:
        conn.close()

    # 2. 建表(可重复)
    with engine.begin() as c:
        for stmt in _iter_statements(ROOT / "sql" / "init.sql"):
            c.execute(text(stmt))

    # 3. 清空全部表,保证每次会话状态确定
    with engine.begin() as c:
        c.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for table in reversed(Base.metadata.sorted_tables):
            c.execute(text(f"TRUNCATE TABLE {table.name}"))
        c.execute(text("SET FOREIGN_KEY_CHECKS=1"))

    # 4. 种子数据
    with engine.begin() as c:
        for stmt in _iter_statements(ROOT / "sql" / "seed.sql"):
            c.execute(text(stmt))
        for stmt in _iter_statements(ROOT / "sql" / "seed_knowledge.sql"):
            c.execute(text(stmt))

    # 5. 知识库切分与向量化入库
    from app.models import KnowledgeDoc
    from app.services.knowledge import ingest_doc
    from sqlalchemy import select

    db = SessionLocal()
    try:
        for doc in db.scalars(select(KnowledgeDoc)).all():
            ingest_doc(doc, db, commit=True)
            db.refresh(doc)
            assert doc.status == "ready", f"入库失败: {doc.title} {doc.error_msg}"
    finally:
        db.close()

    knowledge_index.reload(SessionLocal())
    yield


@pytest.fixture()
def db():
    """每个测试一个独立会话。"""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db):
    """TestClient,get_db 依赖替换为测试会话。"""

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture()
def clean_index():
    """测试结束后从测试库重载索引,清掉本测试写入的临时切片。"""
    yield
    s = SessionLocal()
    try:
        knowledge_index.reload(s)
    finally:
        s.close()
