"""提示词集合：陪伴对话、情绪分析、风险评估。"""

from app.agents.prompts.companion_prompt import COMPANION_SYSTEM_PROMPT, build_companion_messages
from app.agents.prompts.emotion_prompt import EMOTION_ANALYSIS_PROMPT, build_emotion_messages
from app.agents.prompts.risk_prompt import (
    RISK_ALERT_TEXT,
    RISK_SYSTEM_PROMPT,
    build_risk_messages,
)

__all__ = [
    "COMPANION_SYSTEM_PROMPT",
    "EMOTION_ANALYSIS_PROMPT",
    "RISK_ALERT_TEXT",
    "RISK_SYSTEM_PROMPT",
    "build_companion_messages",
    "build_emotion_messages",
    "build_risk_messages",
]
