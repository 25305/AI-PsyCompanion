"""AI 对话编排：保存消息 -> 组装上下文 -> Agent 流式产出 -> 落库。

对外只暴露 ``stream_reply``，产出 ``(事件名, 数据)`` 二元组，
事件名固定为 ``delta / tool / ref / done / error``，由路由层转换为 SSE。

上下文策略：始终取最近 12 条消息进入提示词；更早的消息压缩成摘要写入
``conversations.summary``，摘要以 system 消息的形式参与下文，兼顾成本与记忆连续性。
"""

from typing import AsyncIterator, Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.core.exceptions import AppException, BadRequestError
from app.core.logging import get_logger
from app.models import Message
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import MessageRepository
from app.services import build_model, normalize_page, run_sync
from app.services.conversation_service import ConversationService
from app.services.emotion_service import detect_risk_level
from app.services.model_client import get_model_client

logger = get_logger("app.services.chat")

# 参与上下文的历史消息条数上限
CONTEXT_MESSAGE_LIMIT = 12
# 触发摘要时一次性抓取的消息条数上限（覆盖更早对话）
CONTEXT_FETCH_LIMIT = 60
# 摘要文本最大长度
SUMMARY_MAX_CHARS = 220
# 单条消息进入摘要时的截断长度
SUMMARY_ITEM_CHARS = 80
# 自动生成的会话标题最大长度
AUTO_TITLE_LENGTH = 20

# 摘要缓存：conversation_id -> (已摘要的最大消息 ID, 摘要文本)
# TODO: 多实例部署时应放入 Redis，与停止信号一起下沉
_SUMMARY_CACHE: Dict[int, Tuple[int, str]] = {}

SUMMARY_SYSTEM_PROMPT = (
    "你是对话压缩助手。请把用户与心理陪伴助手的较早对话，压缩成不超过 200 字的中文摘要。"
    "必须保留：用户的主要困扰、反复出现的情绪、已给出的建议要点。"
    "不要编造内容，不要输出 Markdown，不要输出标题。"
)


class ChatService:
    """对话服务。"""

    # 停止信号：TODO 多进程 / 多实例部署时应改用 Redis 共享
    _stopped: Set[int] = set()

    def __init__(self, db: Session) -> None:
        self.db = db
        self.conversation_service = ConversationService(db)
        self.conversation_repo = ConversationRepository(db)
        self.message_repo = MessageRepository(db)

    # ---------- 主流程 ----------
    async def stream_reply(
        self,
        user,
        conversation_id: Optional[int],
        content: str,
    ) -> AsyncIterator[Tuple[str, dict]]:
        """流式生成回复，逐条产出事件。"""
        text = (content or "").strip()
        if not text:
            yield ("error", {"code": 40001, "message": "消息内容不能为空"})
            return

        # 1. 取会话（不存在则新建）
        try:
            conversation = self._prepare_conversation(user, conversation_id, text)
        except AppException as exc:
            yield ("error", {"code": exc.code, "message": exc.message})
            return

        cid = getattr(conversation, "id", None)
        # 风险等级一并落到消息表，便于管理端做危机筛查
        risk_level = detect_risk_level(text)

        # 2. 保存用户消息
        user_message = self._save_message(conversation, "user", text, {"risk_level": risk_level})

        # 3. 组装上下文：最近 12 条 + 更早消息的摘要
        history = self._load_history(conversation)

        # 4. Agent 流式产出
        # 局部导入：agents 依赖 services，模块级导入会形成循环依赖
        from app.agents.companion_agent import CompanionAgent

        agent = CompanionAgent(self.db, user)
        agent.history = history  # 复用已查询的上下文，避免重复查库

        collected: List[str] = []
        failed = False
        stopped = False
        async for event, data in agent.stream_reply(conversation, text):
            if event == "delta":
                collected.append(data.get("content") or "")
            elif event == "error":
                failed = True
            yield (event, data)

            if cid in self._stopped:
                self._stopped.discard(cid)
                stopped = True
                break

        # 5. 保存助手消息（error 场景不落空消息）
        answer = "".join(collected).strip()
        assistant_message = None
        if answer:
            assistant_message = self._save_message(
                conversation,
                "assistant",
                answer,
                {"risk_level": "high" if risk_level == "high" else None},
            )

        yield (
            "done",
            {
                "conversationId": cid,
                "userMessageId": getattr(user_message, "id", None),
                "messageId": getattr(assistant_message, "id", None),
                "content": answer,
                "finished": not failed,
                "stopped": stopped,
            },
        )

    # ---------- 停止 ----------
    def stop(self, user, conversation_id: int) -> bool:
        """请求停止当前会话的流式输出。"""
        if not conversation_id:
            raise BadRequestError("会话 ID 不能为空")
        # 校验归属，避免越权操作
        self.conversation_service.get(user, conversation_id)
        self._stopped.add(int(conversation_id))
        logger.info("用户请求停止生成: user=%s conversation=%s", getattr(user, "id", None), conversation_id)
        return True

    # ---------- 内部工具 ----------
    def _prepare_conversation(self, user, conversation_id: Optional[int], text: str):
        """获取已有会话，或按首条消息自动建会话。"""
        if conversation_id:
            return self.conversation_service.get(user, conversation_id)

        title = text[:AUTO_TITLE_LENGTH] or "新的对话"
        return self.conversation_service.create(
            user, {"title": title, "type": "normal", "counselor_id": None}
        )

    def _save_message(self, conversation, role: str, content: str, extra: Optional[dict] = None):
        """保存一条消息，失败时记录日志但不中断对话。"""
        conversation_id = getattr(conversation, "id", None)
        if not conversation_id:
            return None
        try:
            data = {
                "conversation_id": conversation_id,
                "role": role,
                "content": content,
            }
            data.update(extra or {})
            message = self.message_repo.create(build_model(Message, data))
            self.conversation_service.touch(conversation)
            return message
        except Exception as exc:
            self.db.rollback()
            logger.warning("消息保存失败: %s", exc)
            return None

    def _load_history(self, conversation) -> List[dict]:
        """组装提示词上下文：最近 N 条 + 更早对话的摘要。"""
        conversation_id = getattr(conversation, "id", None)
        if not conversation_id:
            return []
        try:
            items, _ = normalize_page(
                self.message_repo.list_by_conversation(
                    conversation_id, 1, CONTEXT_FETCH_LIMIT
                )
            )
        except Exception as exc:
            logger.warning("会话上下文加载失败: %s", exc)
            return []

        messages = sorted(items, key=lambda item: getattr(item, "id", 0) or 0)
        if len(messages) <= CONTEXT_MESSAGE_LIMIT:
            return self._to_context(messages)

        older = messages[:-CONTEXT_MESSAGE_LIMIT]
        recent = messages[-CONTEXT_MESSAGE_LIMIT:]

        history: List[dict] = []
        summary = self._ensure_summary(conversation, older)
        if summary:
            # system 角色由 build_companion_messages 合并进系统提示词
            history.append({"role": "system", "content": f"【早前对话摘要】{summary}"})
        history.extend(self._to_context(recent))
        return history

    @staticmethod
    def _to_context(messages: List) -> List[dict]:
        """把 ORM 消息转换为模型入参格式。"""
        context: List[dict] = []
        for item in messages:
            role = getattr(item, "role", "user") or "user"
            if role not in ("user", "assistant"):
                role = "user"
            content = (getattr(item, "content", "") or "").strip()
            if content:
                context.append({"role": role, "content": content})
        return context

    def _ensure_summary(self, conversation, older: List) -> str:
        """生成（或复用）早前对话摘要，并写回 conversations.summary。"""
        conversation_id = getattr(conversation, "id", None)
        if not conversation_id or not older:
            return ""

        last_id = getattr(older[-1], "id", 0) or 0
        cached = _SUMMARY_CACHE.get(conversation_id)
        if cached and cached[0] == last_id:
            return cached[1]

        existing = (getattr(conversation, "summary", "") or "").strip()
        summary = self._summarize_with_model(existing, older)
        if not summary:
            summary = self._summarize_locally(existing, older)

        # 写回会话摘要；失败只记日志，不影响本轮对话
        try:
            self.conversation_repo.update(conversation, {"summary": summary})
        except Exception as exc:
            self.db.rollback()
            logger.warning("会话摘要写入失败: %s", exc)

        _SUMMARY_CACHE[conversation_id] = (last_id, summary)
        return summary

    def _summarize_with_model(self, existing: str, older: List) -> str:
        """调用大模型生成摘要；未配置或失败时返回空串，由本地兜底。"""
        model = get_model_client()
        if not model.available:
            return ""

        transcript = self._build_transcript(older)
        prompt = [
            {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"已有摘要：{existing or '无'}\n\n"
                    f"较早的对话记录：\n{transcript}\n\n"
                    "请输出合并后的摘要，控制在 200 字以内。"
                ),
            },
        ]
        try:
            text = run_sync(model.chat(prompt, temperature=0.2))
        except Exception as exc:
            logger.warning("会话摘要生成失败，降级为本地摘要: %s", exc)
            return ""
        return (text or "").strip()[:SUMMARY_MAX_CHARS]

    @staticmethod
    def _build_transcript(older: List) -> str:
        """把较早的消息拼成精简文本（单条截断，总量受控）。"""
        lines: List[str] = []
        for item in older:
            role = getattr(item, "role", "user") or "user"
            label = "用户" if role == "user" else "助手"
            content = (getattr(item, "content", "") or "").strip()
            if not content:
                continue
            lines.append(f"{label}：{content[:SUMMARY_ITEM_CHARS]}")
        return "\n".join(lines)[:2000]

    def _summarize_locally(self, existing: str, older: List) -> str:
        """无模型时的本地摘要：保留已有摘要 + 早前用户表达的关键片段。"""
        parts: List[str] = []
        if existing:
            parts.append(existing)
        user_lines = [
            (getattr(item, "content", "") or "").strip()[:SUMMARY_ITEM_CHARS]
            for item in older
            if (getattr(item, "role", "") or "") == "user"
        ]
        if user_lines:
            parts.append("；".join(user_lines))
        return "，".join(part for part in parts if part)[:SUMMARY_MAX_CHARS]
