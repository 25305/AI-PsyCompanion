"""工具注册中心。

支持两种注册方式：

    @registry.register            # 装饰器（可以是类，也可以是实例）
    class MyTool(BaseTool): ...

    registry.register(MyTool())   # 直接注册实例

    @registry.register_tool       # 装饰器别名
    ...
"""

from typing import Any, Dict, List, Optional

from app.core.exceptions import BadRequestError
from app.core.logging import get_logger

logger = get_logger("app.agents.tool_registry")


class ToolRegistry:
    """工具注册与执行。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Any] = {}

    # ---------- 注册 ----------
    def register(self, tool_cls_or_instance: Any) -> Any:
        """注册工具，返回入参本身以支持装饰器用法。"""
        instance = tool_cls_or_instance() if isinstance(tool_cls_or_instance, type) else tool_cls_or_instance
        name = getattr(instance, "name", None)
        if not name:
            raise ValueError("工具缺少 name 属性，无法注册")
        if not callable(getattr(instance, "run", None)):
            raise ValueError(f"工具 {name} 未实现 run 方法")

        self._tools[name] = instance
        logger.debug("注册工具: %s", name)
        return tool_cls_or_instance

    # 装饰器别名
    register_tool = register

    # ---------- 查询 ----------
    def list_tools(self) -> List[dict]:
        """返回可供大模型挑选的工具描述列表。"""
        return [
            {
                "name": tool.name,
                "description": getattr(tool, "description", "") or "",
                "parameters": getattr(tool, "parameters_schema", None) or {},
            }
            for tool in self._tools.values()
        ]

    def get_tool(self, name: str) -> Optional[Any]:
        """按名称获取工具实例。"""
        return self._tools.get(name)

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    # ---------- 执行 ----------
    async def execute(self, name: str, args: dict) -> dict:
        """校验参数并执行工具，返回可序列化结果。"""
        tool = self.get_tool(name)
        if tool is None:
            raise BadRequestError(f"未知工具: {name}")

        # 参数校验失败在 BaseTool.validate_args 中转为 BadRequestError
        validated = tool.validate_args(args or {})
        result = await tool.run(**validated)
        if not isinstance(result, dict):
            raise BadRequestError(f"工具 {name} 返回值必须是 dict")
        return result


# 模块级单例，agents/tools/__init__.py 在导入时完成注册
registry = ToolRegistry()
