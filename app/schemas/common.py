"""统一响应体封装与通用序列化工具。"""
from datetime import datetime, timedelta


def ok(data=None, message: str = "success") -> dict:
    return {"code": 0, "message": message, "data": data}


def page_data(total: int, items: list, page: int, page_size: int) -> dict:
    """列表接口统一返回 total、list 两个字段(附 page、page_size 便于前端)。"""
    return {"total": total, "list": items, "page": page, "page_size": page_size}


def dt_str(dt: datetime | None) -> str | None:
    """时间统一序列化为 'YYYY-MM-DD HH:MM:SS'(东八区)。"""
    if dt is None:
        return None
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def parse_date(s: str, end: bool = False) -> datetime:
    """解析 'YYYY-MM-DD';end=True 时返回当天最后一刻(用于闭区间筛选)。"""
    d = datetime.strptime(s, "%Y-%m-%d")
    if end:
        d = d + timedelta(days=1) - timedelta(microseconds=1)
    return d
