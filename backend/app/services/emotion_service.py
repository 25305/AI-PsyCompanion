"""情绪识别与分析业务逻辑。

策略：优先调用大模型输出结构化 JSON；模型未配置或解析失败时，
回退到关键词规则，保证无密钥环境下核心功能仍可用。

注意：情绪强度统一为 0—1 的浮点数（与数据层保持一致），
风险等级取 none / low / medium / high。
"""

import json
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BadRequestError, NotFoundError, PermissionDeniedError
from app.core.logging import get_logger
from app.models import EmotionRecord, Reminder
from app.repositories.emotion_repository import EmotionRepository
from app.repositories.reminder_repository import ReminderRepository
from app.schemas.emotion import EmotionResult
from app.services import build_model, normalize_page, run_sync

logger = get_logger("app.services.emotion")

# 高风险预警提醒的标题（去重与展示都用它）
RISK_ALERT_TITLE = "心理支持提醒：请及时联系校内心理咨询中心"
# 预警提醒的触发时间：生成后 1 小时
RISK_ALERT_DELAY_HOURS = 1
# 提醒内容（不写入任何对话原文，避免隐私扩散）
RISK_ALERT_CONTENT = (
    "系统检测到你近期的情绪表达需要更多关注。校内心理咨询中心可预约免费一对一咨询，"
    "也可拨打全国心理援助热线 12356；如情况紧急请立即拨打 120 或 110。"
)

# ---------- 关键词规则表 ----------
# TODO: 规则表可迁移到配置文件，便于运营同学维护
EMOTION_KEYWORDS: Dict[str, List[str]] = {
    "焦虑": ["焦虑", "紧张", "担心", "不安", "害怕", "心慌", "恐惧", "忐忑", "坐立不安"],
    "抑郁": ["抑郁", "难过", "低落", "沮丧", "绝望", "没意义", "提不起", "想哭", "没兴趣", "空虚"],
    "压力": ["压力", "考试", "作业", "截止", "绩点", "考研", "面试", "加班", "实习", "赶due"],
    "愤怒": ["愤怒", "生气", "气死", "烦躁", "恼火", "讨厌", "不公平", "凭什么"],
    "孤独": ["孤独", "孤单", "一个人", "没人", "被排挤", "没人理解", "隔离"],
    "开心": ["开心", "高兴", "兴奋", "快乐", "轻松", "顺利", "满足", "感激", "感恩", "幸福"],
    "平静": ["平静", "放松", "安静", "稳定", "还好", "一般", "没什么感觉"],
}

# 压力源关键词
STRESS_SOURCE_KEYWORDS: Dict[str, List[str]] = {
    "学业": ["学业", "考试", "作业", "绩点", "论文", "答辩", "考研", "保研", "挂科"],
    "人际": ["人际", "室友", "朋友", "同学", "社团", "冲突", "孤立", "被排挤"],
    "家庭": ["家庭", "父母", "爸妈", "家里", "亲人", "催婚"],
    "情感": ["恋爱", "分手", "男朋友", "女朋友", "喜欢的人", "暗恋"],
    "经济": ["经济", "钱", "生活费", "兼职", "穷", "负担"],
    "健康": ["健康", "失眠", "睡不着", "身体", "生病", "疼", "医院"],
}

# 支持需求关键词
SUPPORT_NEED_KEYWORDS: Dict[str, List[str]] = {
    "情绪疏导": ["难受", "崩溃", "想哭", "焦虑", "压抑", "喘不过气"],
    "建议指导": ["怎么办", "建议", "方法", "如何", "该怎么"],
    "陪伴倾听": ["想找人", "陪我", "聊聊", "倾诉", "没人听"],
}

# 高风险词：命中即判定 risk_level="high"
RISK_KEYWORDS = (
    "自杀",
    "自残",
    "不想活",
    "想死",
    "轻生",
    "结束生命",
    "活不下去",
    "伤害自己",
    "了断",
)

# 中风险词：持续情绪困扰，需要重点关注
MEDIUM_RISK_KEYWORDS = ("绝望", "崩溃", "撑不住", "没有意义", "无望", "失眠严重")


def detect_risk_level(text: str) -> str:
    """基于关键词快速判定风险等级（none / medium / high）。"""
    content = text or ""
    if any(word in content for word in RISK_KEYWORDS):
        return "high"
    if any(word in content for word in MEDIUM_RISK_KEYWORDS):
        return "medium"
    return "none"


def detect_emotion_keywords(text: str) -> str:
    """基于关键词返回最主要的情绪标签，无命中时返回“平静”。"""
    content = text or ""
    scores = {
        emotion: sum(1 for word in words if word in content)
        for emotion, words in EMOTION_KEYWORDS.items()
    }
    best = max(scores, key=lambda key: scores[key]) if scores else "平静"
    return best if scores.get(best, 0) > 0 else "平静"


def _match_label(text: str, rules: Dict[str, List[str]], default: Optional[str] = None):
    """返回命中最多的标签。"""
    content = text or ""
    scores = {label: sum(1 for word in words if word in content) for label, words in rules.items()}
    best = max(scores, key=lambda key: scores[key]) if scores else None
    if best and scores.get(best, 0) > 0:
        return best
    return default


def _extract_json(raw: str) -> Optional[dict]:
    """从模型输出中提取第一个 JSON 对象（兼容 ```json 代码块）。"""
    if not raw:
        return None
    text = raw.strip()
    if "```" in text:
        match = re.search(r"```(?:json)?\s*(.+?)```", text, re.S)
        if match:
            text = match.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


class EmotionService:
    """情绪分析与情绪记录。"""

    def __init__(self, db: Optional[Session] = None) -> None:
        self.db = db
        self.emotion_repo = EmotionRepository(db) if db is not None else None
        self.reminder_repo = ReminderRepository(db) if db is not None else None

    # ---------- 分析 ----------
    def analyze(self, text: str) -> EmotionResult:
        """分析一段文本的情绪。"""
        content = (text or "").strip()
        if not content:
            raise BadRequestError("待分析的文本不能为空")

        if settings.model_configured:
            try:
                result = self._analyze_by_model(content)
                if result is not None:
                    return result
            except Exception as exc:  # 模型异常时降级，不影响主流程
                logger.warning("大模型情绪分析失败，降级为关键词规则: %s", exc)

        return self._analyze_by_keywords(content)

    def _analyze_by_model(self, content: str) -> Optional[EmotionResult]:
        """调用大模型进行情绪分析。"""
        # 局部导入：避免 services 与 agents 包在模块导入阶段互相依赖
        from app.agents.prompts.emotion_prompt import build_emotion_messages
        from app.services.model_client import get_model_client

        messages = build_emotion_messages(content)
        raw = run_sync(get_model_client().chat(messages, temperature=0.2))
        data = _extract_json(raw)
        if not data:
            return None

        emotion = str(data.get("emotion") or "").strip() or "平静"
        risk_level = str(data.get("risk_level") or "").strip().lower()
        if risk_level not in ("none", "low", "medium", "high"):
            risk_level = detect_risk_level(content)
        # 关键词命中高风险时以规则为准，避免模型漏判
        if detect_risk_level(content) == "high":
            risk_level = "high"

        return EmotionResult(
            emotion=emotion,
            intensity=self._clamp_intensity(data.get("intensity")),
            stress_source=str(data.get("stress_source") or "").strip() or None,
            support_need=str(data.get("support_need") or "").strip() or None,
            risk_level=risk_level,
            reason=str(data.get("reason") or "")[:200] or "大模型情绪分析结果",
        )

    def _analyze_by_keywords(self, content: str) -> EmotionResult:
        """关键词规则兜底分析。"""
        emotion = detect_emotion_keywords(content)
        hit_count = sum(1 for word in EMOTION_KEYWORDS.get(emotion, []) if word in content)
        # 命中关键词越多强度越高：基础 0.4，单次命中 +0.15
        intensity = self._clamp_intensity(0.4 + hit_count * 0.15)
        risk_level = detect_risk_level(content)
        if risk_level == "high":
            intensity = 1.0

        return EmotionResult(
            emotion=emotion,
            intensity=intensity,
            stress_source=_match_label(content, STRESS_SOURCE_KEYWORDS),
            support_need=_match_label(content, SUPPORT_NEED_KEYWORDS, default="情绪疏导"),
            risk_level=risk_level,
            reason="关键词规则匹配结果",
        )

    @staticmethod
    def _clamp_intensity(value: Any) -> float:
        """把强度归一化到 0—1，保留两位小数。"""
        try:
            number = float(value)
        except (TypeError, ValueError):
            return 0.5
        return round(max(0.0, min(1.0, number)), 2)

    # ---------- 记录 ----------
    def save_record(
        self,
        user_id: int,
        result: EmotionResult,
        source: str = "chat",
        conversation_id: Optional[int] = None,
        message_id: Optional[int] = None,
        diary_id: Optional[int] = None,
    ):
        """持久化一条情绪记录。"""
        if self.emotion_repo is None:
            raise BadRequestError("情绪记录需要数据库会话")
        if user_id is None:
            raise BadRequestError("缺少用户信息")

        data = {
            "user_id": int(user_id),
            "diary_id": diary_id,
            "conversation_id": conversation_id,
            "message_id": message_id,
            "emotion": getattr(result, "emotion", None) or "平静",
            "intensity": self._clamp_intensity(getattr(result, "intensity", 0.5)),
            "stress_source": getattr(result, "stress_source", None),
            "support_need": getattr(result, "support_need", None),
            "source": source,
            "recorded_at": datetime.now(),
        }
        record = self.emotion_repo.create(build_model(EmotionRecord, data))

        # 高风险自动预警：命中 high 时生成求助提醒（失败不影响记录主流程）
        if getattr(result, "risk_level", "none") == "high":
            try:
                self.raise_risk_alert(
                    user_id=user_id,
                    result=result,
                    source=source,
                    conversation_id=conversation_id,
                    message_id=message_id,
                )
            except Exception as exc:
                self.db.rollback()
                logger.warning("高风险预警生成失败: %s", exc)

        return record

    # ---------- 高风险预警 ----------
    def raise_risk_alert(
        self,
        user_id: int,
        result: EmotionResult,
        source: str = "chat",
        conversation_id: Optional[int] = None,
        message_id: Optional[int] = None,
    ) -> Optional[int]:
        """高风险预警：写审计日志 + 为用户生成一条求助提醒。

        设计说明：
        1. 数据库无独立的预警表，预警通过 ``reminders``（remind_type=custom）落地，
           避免新增表结构，同时可被前端提醒接口直接读取；
        2. 日志只记录用户 ID、来源与消息 ID，**不记录对话原文**，符合隐私约束；
        3. 同一用户存在未处理的同类提醒时不重复创建，避免刷屏。
        """
        if user_id is None:
            return None
        if getattr(result, "risk_level", "none") != "high":
            return None

        logger.warning(
            "高风险情绪预警: user=%s source=%s conversation=%s message=%s emotion=%s",
            user_id,
            source,
            conversation_id,
            message_id,
            getattr(result, "emotion", None),
        )

        if self.reminder_repo is None:
            return None
        if self._has_pending_alert(user_id):
            logger.info("用户 %s 已存在未处理的预警提醒，跳过重复创建", user_id)
            return None

        reminder = self.reminder_repo.create(
            build_model(
                Reminder,
                {
                    "user_id": int(user_id),
                    "title": RISK_ALERT_TITLE,
                    "content": RISK_ALERT_CONTENT,
                    "remind_type": "custom",
                    "remind_at": datetime.now() + timedelta(hours=RISK_ALERT_DELAY_HOURS),
                    "repeat_rule": "none",
                    "status": "pending",
                },
            )
        )
        return getattr(reminder, "id", None)

    def _has_pending_alert(self, user_id: int) -> bool:
        """判断用户是否已有未处理的预警提醒。"""
        if self.reminder_repo is None:
            return False
        try:
            items, _ = normalize_page(
                self.reminder_repo.list_by_user(int(user_id), status="pending")
            )
        except Exception as exc:
            logger.warning("查询预警提醒失败: %s", exc)
            return False
        return any(getattr(item, "title", "") == RISK_ALERT_TITLE for item in items)

    def list_records(self, user, page: int = 1, page_size: int = 10):
        """当前用户的情绪记录分页列表。"""
        if self.emotion_repo is None:
            raise BadRequestError("情绪记录需要数据库会话")
        return normalize_page(
            self.emotion_repo.list_by_user(getattr(user, "id"), page, page_size)
        )

    def get_record(self, user, record_id: int):
        """查询单条情绪记录。"""
        if self.emotion_repo is None:
            raise BadRequestError("情绪记录需要数据库会话")
        record = self.emotion_repo.get_by_id(record_id)
        if record is None:
            raise NotFoundError("情绪记录不存在")
        if getattr(record, "user_id", None) != getattr(user, "id", None) and getattr(
            user, "role", None
        ) != "admin":
            raise PermissionDeniedError("无权访问该记录")
        return record
