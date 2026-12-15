"""按 SQLAlchemy 模型建表。

用法（在 backend 目录下）：
    python -m scripts.init_db            # 只建缺失的表
    python -m scripts.init_db --drop     # 先删全部表再重建（危险，需二次确认）
"""

import argparse
import sys
from pathlib import Path

# 保证直接运行 python scripts/init_db.py 时也能找到 app 包
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import inspect  # noqa: E402

import app.models  # noqa: E402,F401  导入子包以注册全部模型元数据
from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="按模型创建数据库表")
    parser.add_argument("--drop", action="store_true", help="先删除所有表再重建（危险操作）")
    args = parser.parse_args()

    if args.drop:
        answer = input("该操作会删除数据库中所有表及数据，确认请输入 yes：").strip().lower()
        if answer not in ("yes", "y"):
            print("已取消。")
            return
        Base.metadata.drop_all(engine)
        print("已删除全部数据表。")

    Base.metadata.create_all(engine)

    tables = inspect(engine).get_table_names()
    print(f"建表完成，当前数据库共 {len(tables)} 张表：")
    for name in tables:
        print(f"  - {name}")


if __name__ == "__main__":
    main()
