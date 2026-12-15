"""Agent 层。

导入 ``tools`` 子包以触发工具注册，再导出 Agent 与注册中心。
"""

from app.agents.tool_registry import ToolRegistry, registry

# 触发工具注册（工具在导入时通过 registry.register 注册）
from app.agents import tools as _tools  # noqa: F401
from app.agents.companion_agent import CompanionAgent

__all__ = ["CompanionAgent", "ToolRegistry", "registry"]
