"""执行 SQL 脚本(init.sql / seed.sql / seed_knowledge.sql)。

用 PyMySQL 显式指定 utf8mb4,避免 Windows 下 mysql 客户端 stdin 编码问题。
用法:
    .venv/Scripts/python scripts/run_sql.py sql/init.sql
    .venv/Scripts/python scripts/run_sql.py sql/seed.sql sql/seed_knowledge.sql
"""
import sys
from pathlib import Path

import pymysql

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402


def split_statements(sql: str) -> list[str]:
    """按分号拆分语句;单行注释直接丢弃,不进入语句缓冲。"""
    stmts: list[str] = []
    buf: list[str] = []
    i = 0
    n = len(sql)
    in_str = False
    while i < n:
        c = sql[i]
        if not in_str and c == "-" and sql[i : i + 2] == "--":
            # 单行注释:整行跳过
            j = sql.find("\n", i)
            i = j if j != -1 else n
            continue
        if c == "'":
            in_str = not in_str
            if in_str and i + 1 < n and sql[i + 1] == "'":
                # SQL 单引号转义 ''
                buf.append("''")
                i += 2
                in_str = not in_str
                continue
        if c == ";" and not in_str:
            stmt = "".join(buf).strip()
            if stmt:
                stmts.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    stmt = "".join(buf).strip()
    if stmt:
        stmts.append(stmt)
    return stmts


def run_sql_file(conn: pymysql.Connection, path: Path) -> None:
    sql = path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        for stmt in split_statements(sql):
            cur.execute(stmt)
    conn.commit()
    print(f"[OK] {path.name} ({len(sql)} bytes, 已提交)")


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    conn = pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        charset="utf8mb4",
        autocommit=False,
    )
    try:
        for arg in sys.argv[1:]:
            run_sql_file(conn, Path(arg))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
