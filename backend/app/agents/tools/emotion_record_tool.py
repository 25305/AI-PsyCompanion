"""情绪记录工具：分析文本情绪并写入 EmotionRecord。"""

from typing import Optional

from pydantic import BaseModel, Field

from app.agents.tools.base_tool import BaseTool, jsonable
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.services.emotion_service import EmotionService

logger = get_logger("app.agents.tools.emotion_record")


class EmotionRecordArgs(BaseModel):
    """入参模型。"""

    content: str = Field(..., min_length=1, description="需要分析并记录的文本内容")
    user_id: Optional[int] = Field(None, description="用户 ID，由 Agent 自动注入")


class EmotionRecordTool(BaseTool):
    """情绪记录工具。"""

    name = "emotion_record"
    description = "分析用户文本中的情绪，并将结果写入情绪记录表"
    args_model = EmotionRecordArgs
    parameters_schema = EmotionRecordArgs.model_json_schema()

    async def run(self, **kwargs) -> dict:
        args = self.validate_args(kwargs)
        db = SessionLocal()
        try:
            service = EmotionService(db)
            result = service.analyze(args["content"])
            record = None
            if args.get("user_id"):
                # save_record 内部会在 risk_level=high 时自动生成预警提醒
                record = service.save_record(int(args["user_id"]), result, source="chat")
            risk_level = getattr(result, "risk_level", None)
            return jsonable(
                {
                    "record_id": getattr(record, "id", None),
                    "emotion": getattr(result, "emotion", None),
                    "intensity": getattr(result, "intensity", None),
                    "stress_source": getattr(result, "stress_source", None),
                    "support_need": getattr(result, "support_need", None),
                    "risk_level": risk_level,
                    "risk_notified": risk_level == "high",
                    "reason": getattr(result, "reason", None),
                }
            )
        finally:
            db.close()
