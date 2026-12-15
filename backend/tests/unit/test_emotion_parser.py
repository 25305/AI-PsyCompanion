"""EmotionService 情绪分析单元测试。

未配置 MODEL_API_KEY 时 analyze 走关键词规则兜底，
这里验证标签命中、返回字段完整性与风险等级判定。
"""

import pytest

from app.core.exceptions import BadRequestError
from app.services.emotion_service import EmotionService

# EmotionResult 的全部字段（序列化时使用别名）
EXPECTED_FIELDS = {
    "emotion",
    "intensity",
    "stressSource",
    "supportNeed",
    "riskLevel",
    "reason",
}

EMOTION_LABELS = {"焦虑", "抑郁", "压力", "愤怒", "孤独", "开心", "平静"}


@pytest.fixture()
def service() -> EmotionService:
    """情绪分析不依赖数据库会话，直接构造即可。"""
    return EmotionService()


def test_analyze_anxiety_by_keywords(service):
    """焦虑类文本应命中“焦虑”标签。"""
    result = service.analyze("最近总是很焦虑，很紧张，晚上一直担心得睡不着")
    assert result.emotion == "焦虑"
    assert 0.0 <= result.intensity <= 1.0
    assert result.risk_level == "none"


def test_analyze_depression_by_keywords(service):
    """抑郁类文本应命中“抑郁”标签。"""
    result = service.analyze("这段时间特别难过，情绪很低落，什么都提不起兴趣")
    assert result.emotion == "抑郁"
    assert result.risk_level == "none"


def test_analyze_stress_by_keywords(service):
    """学业压力类文本应命中“压力”标签。"""
    result = service.analyze("作业太多，压力很大，还要熬夜赶due")
    assert result.emotion == "压力"


def test_analyze_returns_complete_fields(service):
    """返回结果字段必须完整且类型正确。"""
    result = service.analyze("明天要答辩了，我很焦虑")
    dumped = result.model_dump(by_alias=True)
    assert EXPECTED_FIELDS == set(dumped)
    assert isinstance(dumped["emotion"], str) and dumped["emotion"]
    assert isinstance(dumped["intensity"], float)
    assert dumped["riskLevel"] in ("none", "low", "medium", "high")
    assert isinstance(dumped["reason"], str)


def test_analyze_high_risk_text(service):
    """含“自杀”等高风险词时 risk_level 必须为 high。"""
    result = service.analyze("我真的撑不下去了，有时候会想自杀")
    assert result.risk_level == "high"
    # 高风险时强度固定为 1.0，便于后台预警
    assert result.intensity == 1.0


def test_analyze_medium_risk_text(service):
    """持续情绪困扰（崩溃 / 撑不住）判定为 medium。"""
    result = service.analyze("感觉自己快要崩溃了，真的撑不住")
    assert result.risk_level == "medium"


def test_analyze_empty_text_raises_business_error(service):
    """空文本由业务异常拦截，而不是抛出未处理异常。"""
    with pytest.raises(BadRequestError):
        service.analyze("")
    with pytest.raises(BadRequestError):
        service.analyze("    ")


def test_analyze_overlong_text_not_crash(service):
    """超长文本（远超接口 2000 字限制）也能正常分析。"""
    text = "今天很焦虑，考试压力好大。" * 800
    result = service.analyze(text)
    assert result.emotion in EMOTION_LABELS
    assert 0.0 <= result.intensity <= 1.0


def test_analyze_support_need_default(service):
    """未命中支持需求关键词时给出默认值“情绪疏导”。"""
    result = service.analyze("今天天气不错，状态还行")
    assert result.support_need == "情绪疏导"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [(5, 1.0), (-1, 0.0), (0.333, 0.33), ("abc", 0.5), (None, 0.5)],
)
def test_clamp_intensity(service, raw, expected):
    """强度归一化到 0—1 并保留两位小数。"""
    assert service._clamp_intensity(raw) == expected


class TestHighRiskAlert:
    """高风险预警：命中 high 生成求助提醒，普通情绪不触发，且同用户不重复。"""

    @staticmethod
    def _create_user(db) -> object:
        from app.core.security import hash_password
        from app.models import User

        user = User(
            username="risk_alert_user",
            password_hash=hash_password("Passw0rd123"),
            nickname="测试用户",
            role="student",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def test_high_risk_creates_single_reminder(self, db):
        from app.models import Reminder
        from app.schemas.emotion import EmotionResult
        from app.services.emotion_service import RISK_ALERT_TITLE

        user = self._create_user(db)
        service = EmotionService(db)
        high = EmotionResult(emotion="抑郁", intensity=1.0, risk_level="high", reason="测试")

        service.save_record(user.id, high, source="chat")
        reminders = db.query(Reminder).filter(Reminder.user_id == user.id).all()
        assert len(reminders) == 1
        assert reminders[0].title == RISK_ALERT_TITLE
        assert reminders[0].status == "pending"

        # 重复命中不重复创建（去重）
        service.save_record(user.id, high, source="chat")
        assert db.query(Reminder).filter(Reminder.user_id == user.id).count() == 1

    def test_normal_emotion_does_not_alert(self, db):
        from app.models import Reminder
        from app.schemas.emotion import EmotionResult

        user = self._create_user(db)
        EmotionService(db).save_record(
            user.id,
            EmotionResult(emotion="平静", intensity=0.3, risk_level="none"),
            source="chat",
        )
        assert db.query(Reminder).filter(Reminder.user_id == user.id).count() == 0

    def test_raise_risk_alert_ignores_non_high(self, db):
        from app.schemas.emotion import EmotionResult

        user = self._create_user(db)
        service = EmotionService(db)
        assert (
            service.raise_risk_alert(
                user.id, EmotionResult(emotion="焦虑", intensity=0.6, risk_level="medium")
            )
            is None
        )
