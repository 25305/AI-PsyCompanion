"""工具集：导入时把六类工具注册到全局 registry。"""

from app.agents.tool_registry import registry
from app.agents.tools.base_tool import BaseTool, jsonable
from app.agents.tools.breathing_exercise_tool import BreathingExerciseTool
from app.agents.tools.emotion_record_tool import EmotionRecordTool
from app.agents.tools.emotion_sql_agent_tool import EmotionStatsTool
from app.agents.tools.knowledge_search_tool import KnowledgeSearchTool
from app.agents.tools.resource_recommend_tool import ResourceRecommendTool
from app.agents.tools.schedule_reminder_tool import ScheduleReminderTool

# 工具实例：无状态，可全局复用（数据库会话在 run 内部创建与释放）
DEFAULT_TOOLS = (
    EmotionRecordTool(),
    KnowledgeSearchTool(),
    BreathingExerciseTool(),
    ScheduleReminderTool(),
    ResourceRecommendTool(),
    EmotionStatsTool(),
)

for _tool in DEFAULT_TOOLS:
    registry.register(_tool)

__all__ = [
    "BaseTool",
    "BreathingExerciseTool",
    "DEFAULT_TOOLS",
    "EmotionRecordTool",
    "EmotionStatsTool",
    "KnowledgeSearchTool",
    "ResourceRecommendTool",
    "ScheduleReminderTool",
    "jsonable",
    "registry",
]
