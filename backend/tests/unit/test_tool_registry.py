"""工具注册中心与内置工具的单元测试。"""

import asyncio

import pytest

# 导入 tools 子包会触发 6 个内置工具注册到全局 registry
from app.agents import tools as _tools  # noqa: F401
from app.agents.tool_registry import registry
from app.core.exceptions import BadRequestError

REQUIRED_TOOLS = {
    "emotion_record",
    "knowledge_search",
    "breathing_exercise",
    "schedule_reminder",
    "resource_recommend",
    "emotion_stats",
}


def test_list_tools_at_least_six():
    """至少注册 6 个工具，且每项包含必需键。"""
    tools = registry.list_tools()
    assert len(tools) >= 6
    for item in tools:
        assert {"name", "description", "parameters"} <= set(item)
        assert isinstance(item["name"], str) and item["name"]
        assert isinstance(item["description"], str)
        assert isinstance(item["parameters"], dict)
    assert REQUIRED_TOOLS <= {item["name"] for item in tools}


def test_get_tool_hit():
    """按名称能取到工具实例。"""
    tool = registry.get_tool("emotion_record")
    assert tool is not None
    assert tool.name == "emotion_record"
    assert "emotion_record" in registry


def test_get_tool_miss_returns_none():
    """未注册的工具名返回 None（注册中心以 execute 抛错兜底）。"""
    assert registry.get_tool("not_exist_tool") is None
    assert "not_exist_tool" not in registry


def test_execute_breathing_exercise():
    """正常调用：4-7-8 呼吸工具返回结构化引导。"""
    result = asyncio.run(registry.execute("breathing_exercise", {"cycles": 3}))
    assert isinstance(result, dict)
    assert result["cycles"] == 3
    assert result["seconds_per_cycle"] == 19
    assert result["total_seconds"] == 57
    assert len(result["steps"]) == 3
    assert [step["phase"] for step in result["steps"]] == ["inhale", "hold", "exhale"]


def test_execute_unknown_tool_raises():
    """未知工具名应抛业务异常。"""
    with pytest.raises(BadRequestError):
        asyncio.run(registry.execute("not_exist_tool", {}))


def test_execute_invalid_args_raises():
    """参数超出约束（cycles 上限 10）时应抛业务异常。"""
    with pytest.raises(BadRequestError) as exc_info:
        asyncio.run(registry.execute("breathing_exercise", {"cycles": 999}))
    assert "参数不合法" in str(exc_info.value)


def test_execute_missing_required_args_raises():
    """缺少必填参数时同样抛业务异常。"""
    with pytest.raises(BadRequestError):
        asyncio.run(registry.execute("emotion_record", {}))


def test_execute_emotion_record_without_user():
    """不传 user_id 时只分析不落库，返回情绪结果。"""
    result = asyncio.run(
        registry.execute("emotion_record", {"content": "最近复习效率很低，有点焦虑"})
    )
    assert result["record_id"] is None
    assert result["emotion"] == "焦虑"
    assert result["risk_level"] in ("none", "low", "medium", "high")
