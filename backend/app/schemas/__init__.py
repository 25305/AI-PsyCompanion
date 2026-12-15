"""Pydantic 模型统一导出。"""

from app.schemas.auth import ChangePasswordRequest, LoginRequest, RegisterRequest, TokenResponse
from app.schemas.chat import (
    ChatStopRequest,
    ChatStreamRequest,
    DeltaEvent,
    DoneEvent,
    ErrorEvent,
    RefEvent,
    ToolEvent,
)
from app.schemas.common import ApiResponse, PageQuery, PageResult
from app.schemas.conversation import (
    ConversationCreate,
    ConversationOut,
    ConversationUpdate,
)
from app.schemas.diary import DiaryCreate, DiaryOut, DiaryQuery, DiaryUpdate
from app.schemas.emotion import (
    EmotionCategoryItem,
    EmotionCategoryResult,
    EmotionQuery,
    EmotionRecordOut,
    EmotionResult,
    EmotionTrendPoint,
    EmotionTrendResult,
)
from app.schemas.favorite import FavoriteCreate, FavoriteOut
from app.schemas.knowledge import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentOut,
    KnowledgeRebuildResult,
    KnowledgeSearchItem,
    KnowledgeSearchRequest,
)
from app.schemas.message import MessageCreate, MessageListQuery, MessageOut
from app.schemas.reminder import ReminderCreate, ReminderOut, ReminderUpdate
from app.schemas.resource import ResourceCreate, ResourceOut, ResourceQuery, ResourceUpdate
from app.schemas.user import (
    CounselorCreate,
    CounselorOut,
    CounselorUpdate,
    UserCreate,
    UserOut,
    UserProfileUpdate,
    UserUpdate,
)

__all__ = [
    # common
    "ApiResponse",
    "PageQuery",
    "PageResult",
    # auth
    "RegisterRequest",
    "LoginRequest",
    "TokenResponse",
    "ChangePasswordRequest",
    # user
    "UserCreate",
    "UserUpdate",
    "UserProfileUpdate",
    "UserOut",
    "CounselorCreate",
    "CounselorUpdate",
    "CounselorOut",
    # conversation
    "ConversationCreate",
    "ConversationUpdate",
    "ConversationOut",
    # message
    "MessageCreate",
    "MessageOut",
    "MessageListQuery",
    # emotion
    "EmotionResult",
    "EmotionRecordOut",
    "EmotionQuery",
    "EmotionTrendPoint",
    "EmotionTrendResult",
    "EmotionCategoryItem",
    "EmotionCategoryResult",
    # diary
    "DiaryCreate",
    "DiaryUpdate",
    "DiaryOut",
    "DiaryQuery",
    # favorite
    "FavoriteCreate",
    "FavoriteOut",
    # reminder
    "ReminderCreate",
    "ReminderOut",
    "ReminderUpdate",
    # resource
    "ResourceCreate",
    "ResourceUpdate",
    "ResourceOut",
    "ResourceQuery",
    # chat
    "ChatStreamRequest",
    "ChatStopRequest",
    "DeltaEvent",
    "ToolEvent",
    "RefEvent",
    "DoneEvent",
    "ErrorEvent",
    # knowledge
    "KnowledgeDocumentCreate",
    "KnowledgeDocumentOut",
    "KnowledgeSearchRequest",
    "KnowledgeSearchItem",
    "KnowledgeRebuildResult",
]
