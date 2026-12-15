"""情绪分析提示词：要求模型输出结构化 JSON。"""

from typing import List

EMOTION_ANALYSIS_PROMPT = """你是一个情绪识别模块，任务是分析用户文本中的情绪状态。

请只输出一个 JSON 对象，不要输出任何解释、Markdown 代码块或多余文字。

JSON 字段要求：
- emotion: 主情绪，必须是以下之一：焦虑、抑郁、压力、愤怒、孤独、开心、平静
- intensity: 情绪强度，0.0—1.0 之间的小数，0.1 表示几乎无波动，1.0 表示非常强烈
- stress_source: 压力来源，必须是以下之一或 null：学业、人际、家庭、情感、经济、健康
- support_need: 用户当前最需要的支持，必须是以下之一或 null：情绪疏导、建议指导、陪伴倾听
- risk_level: 风险等级，必须是 none / medium / high 之一
- reason: 一句话说明判断依据，不超过 50 字

风险等级判定参考：
- high：出现自伤、自杀意念、绝望无助、无法继续生活等表述
- medium：持续低落、失眠、明显功能受损，但无明确自伤表述
- none：一般情绪波动或积极情绪

注意：你的输出仅用于内部情绪记录，不做医学诊断。"""


def build_emotion_messages(text: str) -> List[dict]:
    """组装情绪分析的 messages。"""
    return [
        {"role": "system", "content": EMOTION_ANALYSIS_PROMPT},
        {"role": "user", "content": (text or "").strip()[:2000]},
    ]
