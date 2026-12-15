"""陪伴对话 Agent。

职责：
1. 用大模型 function calling 选择工具（模型不可用或调用失败时回退关键词规则）；
2. 组装提示词（陪伴人设 + 情绪预判 + 风险提示 + 知识库引用 + 工具结果）；
3. 调用大模型流式输出，产出 ``delta`` 事件；
4. 高风险场景追加求助话术并生成预警提醒；
5. 模型未配置或调用失败时产出 ``error`` 事件，而不是直接崩溃。
"""

import json
from typing import AsyncIterator, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.agents.prompts.companion_prompt import build_companion_messages
from app.agents.prompts.risk_prompt import RISK_ALERT_TEXT
from app.agents.tool_registry import registry
from app.core.exceptions import AppException
from app.core.logging import get_logger
from app.repositories.message_repository import MessageRepository
from app.services import normalize_page
from app.services.emotion_service import (
    EmotionService,
    detect_emotion_keywords,
    detect_risk_level,
)
from app.services.model_client import get_model_client

logger = get_logger("app.agents.companion")

# 工具选择提示词：只让模型决定"要不要用工具、用哪个、传什么参数"
TOOL_SELECTOR_PROMPT = (
    "你是工具调度器。根据用户的这句话，判断是否需要调用某个工具来辅助回复。"
    "只有在确实有帮助时才调用，最多调用 1 个工具；普通倾诉、闲聊不要调用工具。"
    "工具的 user_id、content、query 等上下文参数由系统自动补全，你只需给出真正需要的参数。"
)

# 单次对话最多执行的工具数量
MAX_TOOL_CALLS = 2

# 关键词 -> 工具触发规则（仅作为模型不可用时的兜底）
TOOL_TRIGGER_RULES: Tuple[Tuple[Tuple[str, ...], str], ...] = (
    (("呼吸", "放松练习", "心慌", "很紧张"), "breathing_exercise"),
    (("推荐", "什么资料", "看点什么", "有什么资源"), "resource_recommend"),
    (("情绪统计", "情绪趋势", "最近状态", "回顾一下"), "emotion_stats"),
)


class CompanionAgent:
    """陪伴对话 Agent。"""

    def __init__(self, db: Session, user) -> None:
        self.db = db
        self.user = user
        self.model = get_model_client()
        self.message_repo = MessageRepository(db)
        # 由上层（ChatService）注入的上下文，为空时自行查库
        self.history: List[dict] = []

    # ---------- 主流程 ----------
    async def stream_reply(
        self,
        conversation,
        content: str,
    ) -> AsyncIterator[Tuple[str, dict]]:
        """流式产出 (事件名, 数据) 二元组。"""
        text = (content or "").strip()
        if not text:
            yield ("error", {"code": 40001, "message": "消息内容不能为空"})
            return

        risk_level = detect_risk_level(text)
        emotion = detect_emotion_keywords(text)

        # 1. 知识库检索引用
        references = self._retrieve_references(text)
        if references:
            yield ("ref", {"items": references})

        # 2. 工具规划与执行（模型 function calling 优先，失败回退关键词）
        tool_notes: List[str] = []
        for tool_name, args in await self._plan_tools(text):
            try:
                result = await registry.execute(tool_name, args)
            except AppException as exc:
                logger.warning("工具 %s 执行失败: %s", tool_name, exc.message)
                continue
            except Exception as exc:
                logger.exception("工具 %s 执行异常: %s", tool_name, exc)
                continue
            yield ("tool", {"name": tool_name, "result": result})
            tool_notes.append(f"{tool_name}：{json.dumps(result, ensure_ascii=False, default=str)[:300]}")

        # 3. 组装提示词
        messages = build_companion_messages(
            text,
            history=self.history or self._load_history(conversation),
            references=references,
            emotion_hint=f"{emotion} / 强度 {self._estimate_intensity(text)}",
            risk_level=risk_level,
        )
        if tool_notes:
            # 工具结果并入系统提示词，避免模型复述原始 JSON
            messages[0]["content"] += (
                "\n\n【本轮工具执行结果】以下数据由系统工具返回，可在回复中自然使用，"
                "不要直接粘贴 JSON：\n" + "\n".join(tool_notes)
            )

        # 4. 模型未配置：明确报错而不是静默失败
        if not self.model.available:
            yield (
                "error",
                {
                    "code": 50002,
                    "message": "AI 模型未配置，暂时无法提供对话服务，请先在 .env 中填写 MODEL_API_KEY",
                },
            )
            return

        # 5. 流式输出
        try:
            async for piece in self.model.stream_chat(messages):
                yield ("delta", {"content": piece})
        except AppException as exc:
            yield ("error", {"code": exc.code, "message": exc.message})
            return
        except Exception as exc:  # 兜底，避免 SSE 长连接挂起
            logger.exception("对话生成异常: %s", exc)
            yield ("error", {"code": 50000, "message": "对话服务异常，请稍后再试"})
            return

        # 6. 高风险场景追加固定求助话术，并落地预警提醒
        if risk_level == "high":
            yield ("delta", {"content": "\n\n" + RISK_ALERT_TEXT})
            self._raise_risk_alert(conversation, text)

    # ---------- 工具规划 ----------
    async def _plan_tools(self, text: str) -> List[Tuple[str, dict]]:
        """决定本轮要执行的工具：模型优先，关键词兜底。"""
        if self.model.available:
            try:
                return await self._plan_tools_by_model(text)
            except Exception as exc:
                logger.warning("大模型工具选择失败，回退关键词规则: %s", exc)
        return self._plan_tools_by_keywords(text)

    async def _plan_tools_by_model(self, text: str) -> List[Tuple[str, dict]]:
        """用 function calling 让模型选择工具与参数。"""
        specs = self._tool_specs()
        if not specs:
            return []

        message = await self.model.chat_raw(
            [
                {"role": "system", "content": TOOL_SELECTOR_PROMPT},
                {"role": "user", "content": text[:1200]},
            ],
            temperature=0.0,
            tools=specs,
            tool_choice="auto",
        )

        plans: List[Tuple[str, dict]] = []
        for call in (message.get("tool_calls") or [])[:MAX_TOOL_CALLS]:
            function = (call or {}).get("function") or {}
            name = (function.get("name") or "").strip()
            if not name or registry.get_tool(name) is None:
                continue
            try:
                raw_args = json.loads(function.get("arguments") or "{}")
            except ValueError:
                raw_args = {}
            args = raw_args if isinstance(raw_args, dict) else {}
            plans.append((name, self._merge_context_args(name, args, text)))
        return plans

    def _plan_tools_by_keywords(self, text: str) -> List[Tuple[str, dict]]:
        """关键词兜底：模型不可用时仍能触发常用工具。"""
        plans: List[Tuple[str, dict]] = []
        user_id = getattr(self.user, "id", None)
        for keywords, tool_name in TOOL_TRIGGER_RULES:
            if not any(word in text for word in keywords):
                continue
            if registry.get_tool(tool_name) is None:
                continue
            plans.append((tool_name, self._build_tool_args(tool_name, text, user_id)))
        return plans[:MAX_TOOL_CALLS]

    @staticmethod
    def _tool_specs() -> List[dict]:
        """把注册中心的工具转换成 OpenAI tools 结构。"""
        specs: List[dict] = []
        for tool in registry.list_tools():
            name = (tool.get("name") or "").strip()
            if not name:
                continue
            specs.append(
                {
                    "type": "function",
                    "function": {
                        "name": name,
                        "description": tool.get("description") or name,
                        "parameters": tool.get("parameters") or {"type": "object", "properties": {}},
                    },
                }
            )
        return specs

    def _merge_context_args(self, name: str, args: dict, text: str) -> dict:
        """补全模型不会主动提供的上下文参数（用户 ID、原文等）。"""
        merged = dict(args or {})
        user_id = getattr(self.user, "id", None)

        if name == "emotion_record":
            merged.setdefault("content", text)
            merged["user_id"] = user_id
        elif name == "knowledge_search":
            merged.setdefault("query", text)
        elif name == "resource_recommend":
            merged.setdefault("keyword", text[:30])
            merged["user_id"] = user_id
        elif name == "emotion_stats":
            merged["user_id"] = user_id
        elif name == "schedule_reminder":
            merged["user_id"] = user_id
        return merged

    @staticmethod
    def _build_tool_args(tool_name: str, text: str, user_id: Optional[int]) -> dict:
        """关键词兜底路径下的工具入参。"""
        if tool_name == "breathing_exercise":
            return {"cycles": 4}
        if tool_name == "resource_recommend":
            return {"user_id": user_id, "keyword": text[:30], "top_k": 3}
        if tool_name == "emotion_stats":
            return {"user_id": user_id, "range": "week"}
        if tool_name == "knowledge_search":
            return {"query": text, "top_k": 3}
        return {"user_id": user_id}

    # ---------- 高风险预警 ----------
    def _raise_risk_alert(self, conversation, text: str) -> None:
        """高风险时落一条预警提醒（失败不影响对话主流程）。"""
        try:
            from app.schemas.emotion import EmotionResult

            service = EmotionService(self.db)
            result = EmotionResult(
                emotion=detect_emotion_keywords(text),
                intensity=1.0,
                risk_level="high",
                reason="对话中命中高风险表述",
            )
            service.raise_risk_alert(
                user_id=getattr(self.user, "id", None),
                result=result,
                source="chat",
                conversation_id=getattr(conversation, "id", None),
            )
        except Exception as exc:
            logger.warning("高风险预警触发失败: %s", exc)

    # ---------- 内部工具 ----------
    def _retrieve_references(self, text: str) -> List[dict]:
        """检索知识库，失败时降级为无引用。"""
        try:
            from app.services.knowledge_service import KnowledgeService

            items = KnowledgeService(self.db).search(text, top_k=3, threshold=0.2)
        except Exception as exc:
            logger.warning("知识库检索失败，跳过引用: %s", exc)
            return []

        references: List[dict] = []
        for item in items or []:
            snippet = getattr(item, "content", None) or getattr(item, "text", "") or ""
            if not snippet:
                continue
            references.append(
                {
                    "title": getattr(item, "title", "") or "知识库片段",
                    "content": snippet,
                    "score": getattr(item, "score", 0) or 0,
                }
            )
        return references

    def _load_history(self, conversation) -> List[dict]:
        """加载最近历史消息（ChatService 未注入时使用）。"""
        conversation_id = getattr(conversation, "id", None)
        if not conversation_id:
            return []
        try:
            items, _ = normalize_page(
                self.message_repo.list_by_conversation(conversation_id, 1, 12)
            )
        except Exception as exc:
            logger.warning("上下文加载失败: %s", exc)
            return []

        items = sorted(items, key=lambda item: getattr(item, "id", 0) or 0)
        return [
            {
                "role": getattr(item, "role", "user") or "user",
                "content": getattr(item, "content", "") or "",
            }
            for item in items
        ]

    @staticmethod
    def _estimate_intensity(text: str) -> float:
        """粗略估计情绪强度（0—1），用于提示词上下文。"""
        markers = ("非常", "特别", "超级", "受不了", "崩溃", "一直", "每天", "！", "!")
        hits = sum(1 for marker in markers if marker in text)
        return round(min(1.0, 0.4 + hits * 0.2), 2)
