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


def test_knowledge_search_fallback_when_empty():
    """知识库无命中时返回兜底话术，便于 Agent 生成自然回复。"""
    result = asyncio.run(
        registry.execute("knowledge_search", {"query": "完全不存在的主题 zzzz"})
    )
    assert result["count"] == 0
    assert result["items"] == []
    assert result["fallback"]


class TestCompanionToolPlanning:
    """陪伴 Agent 的 function calling 工具规划。"""

    @staticmethod
    def _build_agent(db):
        from app.agents.companion_agent import CompanionAgent
        from app.core.security import hash_password
        from app.models import User
        from app.services.model_client import ModelClient

        user = User(
            username="tool_plan_user",
            password_hash=hash_password("Passw0rd123"),
            nickname="测试用户",
            role="student",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        agent = CompanionAgent(db, user)
        # 用独立客户端实例，避免污染全局单例
        agent.model = ModelClient(api_key="test-only-key")
        return agent

    def test_tool_specs_structure(self, db):
        """工具规格转换为 OpenAI tools 结构。"""
        agent = self._build_agent(db)
        specs = agent._tool_specs()
        assert len(specs) >= 6
        for spec in specs:
            assert spec["type"] == "function"
            assert spec["function"]["name"]
            assert isinstance(spec["function"]["parameters"], dict)

    def test_plan_tools_uses_model_tool_calls(self, db):
        """模型返回 tool_calls 时按其选择执行工具，并补齐上下文参数。"""
        agent = self._build_agent(db)

        async def fake_chat_raw(messages, temperature=None, tools=None, tool_choice="auto"):
            return {
                "tool_calls": [
                    {
                        "type": "function",
                        "function": {"name": "breathing_exercise", "arguments": '{"cycles": 2}'},
                    }
                ]
            }

        agent.model.chat_raw = fake_chat_raw
        plans = asyncio.run(agent._plan_tools("我特别紧张，心慌"))
        assert plans == [("breathing_exercise", {"cycles": 2})]

    def test_plan_tools_filters_unknown_tool(self, db):
        """模型给出未注册的工具名时直接忽略。"""
        agent = self._build_agent(db)

        async def fake_chat_raw(messages, temperature=None, tools=None, tool_choice="auto"):
            return {"tool_calls": [{"function": {"name": "not_exist", "arguments": "{}"}}]}

        agent.model.chat_raw = fake_chat_raw
        assert asyncio.run(agent._plan_tools("你好")) == []

    def test_plan_tools_model_error_falls_back_to_keywords(self, db):
        """模型调用异常时回退关键词规则。"""
        agent = self._build_agent(db)

        async def broken_chat_raw(messages, temperature=None, tools=None, tool_choice="auto"):
            raise RuntimeError("模型不可用")

        agent.model.chat_raw = broken_chat_raw
        plans = asyncio.run(agent._plan_tools("我有点心慌，想做个放松练习"))
        assert plans and plans[0][0] == "breathing_exercise"

    def test_keyword_fallback_when_model_missing(self, db):
        """模型未配置（无密钥）时走关键词规则。"""
        agent = self._build_agent(db)
        agent.model = agent.model.__class__(api_key="")
        plans = agent._plan_tools_by_keywords("有什么资源可以推荐吗")
        assert plans and plans[0][0] == "resource_recommend"
