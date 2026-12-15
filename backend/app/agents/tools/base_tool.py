"""工具基类。

所有工具继承 :class:`BaseTool`，声明 name / description / parameters_schema，
并用 Pydantic 参数模型（args_model）完成入参校验。
"""

import json
from abc import ABC, abstractmethod
from typing import Any, Optional, Type

from pydantic import BaseModel
from pydantic import ValidationError

from app.core.exceptions import BadRequestError


def jsonable(data: Any) -> Any:
    """把任意对象转换为可 JSON 序列化的结构（datetime / Decimal / ORM 等）。"""
    return json.loads(json.dumps(data, default=str, ensure_ascii=False))


class BaseTool(ABC):
    """工具抽象基类。"""

    #: 工具唯一名称，供大模型与注册中心调用
    name: str = ""
    #: 工具用途描述，会写入提示词
    description: str = ""
    #: 参数 JSON Schema，供模型理解入参
    parameters_schema: dict = {}
    #: 参数校验模型，为 None 时不做校验
    args_model: Optional[Type[BaseModel]] = None

    @abstractmethod
    async def run(self, **kwargs) -> dict:
        """执行工具，返回 dict（必须可 JSON 序列化）。"""
        raise NotImplementedError

    def validate_args(self, args: Optional[dict]) -> dict:
        """校验并规范化参数，失败抛 BadRequestError。"""
        payload = dict(args or {})
        if self.args_model is None:
            return payload
        try:
            return self.args_model(**payload).model_dump()
        except ValidationError as exc:
            errors = exc.errors()
            detail = errors[0].get("msg") if errors else "参数格式错误"
            field = ".".join(str(part) for part in errors[0].get("loc", ())) if errors else ""
            raise BadRequestError(
                f"工具 {self.name or self.__class__.__name__} 参数不合法: {field} {detail}".strip()
            ) from exc
