"""数据模型统一导出：导入即完成 metadata 注册。"""

from app.models.conversation import Conversation
from app.models.counselor import Counselor
from app.models.emotion_diary import EmotionDiary
from app.models.emotion_record import EmotionRecord
from app.models.exercise_record import ExerciseRecord
from app.models.favorite import Favorite
from app.models.knowledge import KnowledgeChunk, KnowledgeDocument
from app.models.message import Message
from app.models.reminder import Reminder
from app.models.resource import Resource
from app.models.user import User

__all__ = [
    "User",
    "Counselor",
    "Conversation",
    "Message",
    "EmotionDiary",
    "EmotionRecord",
    "Resource",
    "ExerciseRecord",
    "Favorite",
    "Reminder",
    "KnowledgeDocument",
    "KnowledgeChunk",
]
