"""模型基类与东八区时间工具。"""
from datetime import datetime, timedelta, timezone

CN_TZ = timezone(timedelta(hours=8))


def now_cn() -> datetime:
    """返回东八区当前时间(naive)。与 MySQL 会话时区 '+08:00' 一致,入库即为东八区时间。"""
    return datetime.now(CN_TZ).replace(tzinfo=None)
