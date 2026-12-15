"""4-7-8 呼吸放松引导工具。"""

from pydantic import BaseModel, Field

from app.agents.tools.base_tool import BaseTool, jsonable
from app.voice.tts_client import TTSClient


class BreathingExerciseArgs(BaseModel):
    """入参模型。"""

    cycles: int = Field(4, ge=1, le=10, description="练习轮数，建议 4 轮")
    with_sound: bool = Field(False, description="是否需要语音引导")


class BreathingExerciseTool(BaseTool):
    """呼吸放松引导工具（4 秒吸气 - 7 秒屏息 - 8 秒呼气）。"""

    name = "breathing_exercise"
    description = "提供 4-7-8 呼吸放松法的分步引导，用于缓解焦虑与紧张"
    args_model = BreathingExerciseArgs
    parameters_schema = BreathingExerciseArgs.model_json_schema()

    INHALE_SECONDS = 4
    HOLD_SECONDS = 7
    EXHALE_SECONDS = 8

    async def run(self, **kwargs) -> dict:
        args = self.validate_args(kwargs)
        cycles = int(args.get("cycles") or 4)
        single_round = self.INHALE_SECONDS + self.HOLD_SECONDS + self.EXHALE_SECONDS

        steps = [
            {
                "order": 1,
                "phase": "inhale",
                "label": "用鼻子缓慢吸气",
                "seconds": self.INHALE_SECONDS,
                "tip": "吸气时让腹部鼓起，肩膀放松",
            },
            {
                "order": 2,
                "phase": "hold",
                "label": "屏住呼吸",
                "seconds": self.HOLD_SECONDS,
                "tip": "保持轻松，不要憋到不适",
            },
            {
                "order": 3,
                "phase": "exhale",
                "label": "用嘴缓慢呼气",
                "seconds": self.EXHALE_SECONDS,
                "tip": "呼气时间最长，尽量把气吐尽",
            },
        ]

        payload = {
            "name": "4-7-8 呼吸放松法",
            "cycles": cycles,
            "seconds_per_cycle": single_round,
            "total_seconds": single_round * cycles,
            "steps": steps,
            "guide": (
                "找个舒服的姿势坐好，舌尖轻抵上颚，用鼻子吸气 4 秒，屏息 7 秒，"
                "再用嘴缓慢呼气 8 秒，这就是一轮。"
                f"建议连续做 {cycles} 轮，全程约 {single_round * cycles} 秒。"
            ),
            "note": "若过程中出现头晕或不适，请立即停止并恢复自然呼吸。",
        }

        # 语音引导：TTS 已配置时返回可调用的合成接口，未配置时明确说明原因
        if args.get("with_sound"):
            tts = TTSClient()
            payload["audio"] = (
                {
                    "available": True,
                    "endpoint": "/api/v1/voice/synthesize",
                    "voice": tts.voice,
                    "text": payload["guide"],
                }
                if tts.available
                else {
                    "available": False,
                    "reason": "语音合成服务未配置，请在 .env 中填写 TTS_BASE_URL 与 TTS_API_KEY",
                }
            )

        return jsonable(payload)
