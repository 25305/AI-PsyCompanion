"""陪伴对话 Agent。

职责：
1. 组装提示词（陪伴人设 + 情绪预判 + 风险提示 + 知识库引用）；
2. 按需触发工具，并把工具结果作为 ``tool`` 事件抛给前端；
3. 调用大模型流式输出，产出 ``delta`` 事件；
4. 模型未配置或调用失败时产出 ``error`` 事件，而不是直接崩溃。
"""

from typing import AsyncIterator, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.agents.prompts.companion_prompt import build_companion_messages
from app.agents.prompts.risk_prompt import RISK_ALERT_TEXT
from app.agents.tool_registry import registry
from app.core.exceptions import AppException
from app.core.logging import get_logger
from app.repositories.message_repository import MessageRepository
from app.services import normalize_page
from app.services.emotion_service import detect_emotion_keywords, detect_risk_level
from app.services.model_client import get_model_client

logger = get_logger("app.agents.companion")

# 关键词 -> 工具触发规则
# TODO: 改为大模型 function calling / 工具选择，替换当前关键词启发式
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

        # 2. 按需触发工具
        for tool_name, args in self._plan_tools(text):
            try:
                result = await registry.execute(tool_name, args)
                yield ("tool", {"name": tool_name, "result": result})
            except AppException as exc:
                logger.warning("工具 %s 执行失败: %s", tool_name, exc.message)
            except Exception as exc:
                logger.exception("工具 %s 执行异常: %s", tool_name, exc)

        # 3. 组装提示词
        messages = build_companion_messages(
            text,
            history=self.history or self._load_history(conversation),
            references=references,
            emotion_hint=f"{emotion} / 强度 {self._estimate_intensity(text)}",
            risk_level=risk_level,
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

        # 6. 高风险场景追加固定求助话术
        if risk_level == "high":
            yield ("delta", {"content": "\n\n" + RISK_ALERT_TEXT})
            # TODO: 触发高风险预警（写入 EmotionRecord 并推送提醒给辅导员 / 心理中心）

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

    def _plan_tools(self, text: str) -> List[Tuple[str, dict]]:
        """根据关键词决定需要触发的工具。"""
        plans: List[Tuple[str, dict]] = []
        user_id = getattr(self.user, "id", None)
        for keywords, tool_name in TOOL_TRIGGER_RULES:
            if not any(word in text for word in keywords):
                continue
            if registry.get_tool(tool_name) is None:
                continue
            plans.append((tool_name, self._build_tool_args(tool_name, text, user_id)))
        return plans

    @staticmethod
    def _build_tool_args(tool_name: str, text: str, user_id: Optional[int]) -> dict:
        """构造工具入参。"""
        if tool_name == "breathing_exercise":
            return {"cycles": 4}
        if tool_name == "resource_recommend":
            return {"user_id": user_id, "top_k": 3}
        if tool_name == "emotion_stats":
            return {"user_id": user_id, "range": "week"}
        if tool_name == "knowledge_search":
            return {"query": text, "top_k": 3}
        return {"user_id": user_id}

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
