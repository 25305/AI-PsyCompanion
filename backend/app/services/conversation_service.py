"""会话与消息业务逻辑。"""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError, PermissionDeniedError
from app.core.logging import get_logger
from app.models import Conversation, EmotionRecord, Favorite, Message
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import MessageRepository
from app.services import build_model, normalize_page

logger = get_logger("app.services.conversation")

# 会话标题最大长度
_TITLE_MAX_LEN = 30
# 默认会话标题
_DEFAULT_TITLE = "新的对话"


class ConversationService:
    """会话增删改查与消息追加。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.conversation_repo = ConversationRepository(db)
        self.message_repo = MessageRepository(db)

    # ---------- 内部工具 ----------
    @staticmethod
    def _is_admin(user) -> bool:
        return getattr(user, "role", None) == "admin"

    def _get_owned(self, user, conversation_id: int):
        """取出会话并校验归属：不存在 -> NotFound，越权 -> PermissionDenied。"""
        conversation = self.conversation_repo.get_by_id(conversation_id)
        if conversation is None:
            raise NotFoundError("会话不存在")
        owner_id = getattr(conversation, "user_id", None)
        if owner_id is not None and owner_id != getattr(user, "id", None) and not self._is_admin(user):
            raise PermissionDeniedError("无权访问该会话")
        return conversation

    def touch(self, conversation, delta: int = 1) -> None:
        """更新会话的消息条数与最后消息时间。"""
        try:
            conversation.message_count = int(getattr(conversation, "message_count", 0) or 0) + delta
            conversation.last_message_at = datetime.now()
            self.conversation_repo.update(
                conversation,
                {
                    "message_count": conversation.message_count,
                    "last_message_at": conversation.last_message_at,
                },
            )
        except Exception as exc:  # 统计失败不影响主流程
            self.db.rollback()
            logger.warning("会话计数更新失败: %s", exc)

    # ---------- 会话 ----------
    def create(self, user, payload):
        """创建会话。"""
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        title = (data.get("title") or "").strip() or _DEFAULT_TITLE
        data["title"] = title[:_TITLE_MAX_LEN]
        data["user_id"] = getattr(user, "id", None)
        data.setdefault("type", "normal")
        data["status"] = 1

        conversation = self.conversation_repo.create(build_model(Conversation, data))
        logger.info("创建会话: id=%s user=%s", getattr(conversation, "id", None), data["user_id"])
        return conversation

    def list(
        self,
        user,
        page: int = 1,
        page_size: int = 10,
        keyword: Optional[str] = None,
    ):
        """当前用户的会话分页列表。"""
        return normalize_page(
            self.conversation_repo.list_by_user(
                getattr(user, "id"), page, page_size, keyword=(keyword or "").strip() or None
            )
        )

    def get(self, user, conversation_id: int):
        """查询单个会话详情。"""
        return self._get_owned(user, conversation_id)

    def update(self, user, conversation_id: int, payload):
        """更新会话标题 / 状态 / 摘要。"""
        conversation = self._get_owned(user, conversation_id)
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        if not data:
            raise BadRequestError("没有可更新的字段")
        if "status" in data and data["status"] not in (0, 1):
            raise BadRequestError("会话状态不合法，仅支持 0（已结束）或 1（进行中）")
        return self.conversation_repo.update(conversation, data)

    def delete(self, user, conversation_id: int) -> None:
        """删除会话及其全部派生数据。

        数据库外键未配置 ON DELETE CASCADE，需按
        情绪记录 -> 消息收藏 -> 消息 -> 会话 的顺序显式清理，
        避免触发约束完整性错误。
        """
        conversation = self._get_owned(user, conversation_id)
        message_ids = [
            row[0]
            for row in self.db.query(Message.id)
            .filter(Message.conversation_id == conversation_id)
            .all()
        ]
        # 1) 关联到会话的情绪记录（对话中识别产生）
        self.db.query(EmotionRecord).filter(
            EmotionRecord.conversation_id == conversation_id
        ).delete(synchronize_session=False)
        # 2) 仅关联到消息的情绪记录
        if message_ids:
            self.db.query(EmotionRecord).filter(
                EmotionRecord.message_id.in_(message_ids)
            ).delete(synchronize_session=False)
            # 3) 指向这些消息的收藏（多态关联，无数据库外键）
            self.db.query(Favorite).filter(
                Favorite.target_type == "message",
                Favorite.target_id.in_(message_ids),
            ).delete(synchronize_session=False)
        # 4) 会话下的全部消息
        self.db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).delete(synchronize_session=False)
        # 5) 会话本体（仓储层负责提交）
        self.conversation_repo.delete(conversation)

    # ---------- 消息 ----------
    def list_messages(
        self,
        user,
        conversation_id: int,
        page: int = 1,
        page_size: int = 20,
    ):
        """分页获取会话消息，返回 (items, total)。"""
        conversation = self._get_owned(user, conversation_id)
        return normalize_page(
            self.message_repo.list_by_conversation(
                getattr(conversation, "id"), page, page_size
            )
        )

    def append_message(self, user, conversation_id: int, payload):
        """追加一条消息（人工介入 / 系统消息场景）。"""
        conversation = self._get_owned(user, conversation_id)
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        content = (data.get("content") or "").strip()
        if not content:
            raise BadRequestError("消息内容不能为空")
        data["content"] = content
        data.setdefault("role", "user")
        data["conversation_id"] = getattr(conversation, "id")

        message = self.message_repo.create(build_model(Message, data))
        self.touch(conversation)
        return message

    # ---------- 管理端 ----------
    def admin_list(
        self,
        page: int = 1,
        page_size: int = 10,
        keyword: Optional[str] = None,
    ):
        """管理端查询全部会话。"""
        return normalize_page(
            self.conversation_repo.list(
                page=page, page_size=page_size, keyword=(keyword or "").strip() or None
            )
        )
