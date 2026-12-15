"""AI 对话编排：保存消息 -> 组装上下文 -> Agent 流式产出 -> 落库。

对外只暴露 ``stream_reply``，产出 ``(事件名, 数据)`` 二元组，
事件名固定为 ``delta / tool / ref / done / error``，由路由层转换为 SSE。
"""

from typing import AsyncIterator, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.core.exceptions import AppException, BadRequestError
from app.core.logging import get_logger
from app.models import Message
from app.repositories.message_repository import MessageRepository
from app.services import build_model, normalize_page
from app.services.conversation_service import ConversationService

logger = get_logger("app.services.chat")

# 参与上下文的历史消息条数上限
CONTEXT_MESSAGE_LIMIT = 12
# 自动生成的会话标题最大长度
AUTO_TITLE_LENGTH = 20


class ChatService:
    """对话服务。"""

    # 停止信号：TODO 多进程 / 多实例部署时应改用 Redis 共享
    _stopped: Set[int] = set()

    def __init__(self, db: Session) -> None:
        self.db = db
        self.conversation_service = ConversationService(db)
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

        # 2. 保存用户消息
        user_message = self._save_message(conversation, "user", text)

        # 3. 组装上下文：最近 12 条，超出截断
        history = self._load_history(cid)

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
            assistant_message = self._save_message(conversation, "assistant", answer)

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

    def _save_message(self, conversation, role: str, content: str):
        """保存一条消息，失败时记录日志但不中断对话。"""
        conversation_id = getattr(conversation, "id", None)
        if not conversation_id:
            return None
        try:
            message = self.message_repo.create(
                build_model(Message, {"conversation_id": conversation_id, "role": role, "content": content})
            )
            self.conversation_service.touch(conversation)
            return message
        except Exception as exc:
            self.db.rollback()
            logger.warning("消息保存失败: %s", exc)
            return None

    def _load_history(self, conversation_id: Optional[int]) -> List[dict]:
        """加载最近 N 条消息并转换为模型入参格式。"""
        if not conversation_id:
            return []
        try:
            items, _ = normalize_page(
                self.message_repo.list_by_conversation(
                    conversation_id, 1, CONTEXT_MESSAGE_LIMIT
                )
            )
        except Exception as exc:
            logger.warning("会话上下文加载失败: %s", exc)
            return []

        # TODO: 超过 12 条时，将更早的消息压缩为摘要（写入 conversations.summary）后再拼接上下文
        return [
            {
                "role": getattr(item, "role", "user") or "user",
                "content": getattr(item, "content", "") or "",
            }
            for item in items[-CONTEXT_MESSAGE_LIMIT:]
        ]
