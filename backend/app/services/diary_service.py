"""情绪日记业务逻辑。

创建 / 更新日记时自动触发情绪分析，并写入一条 EmotionRecord（source="diary"）。
"""

from datetime import date
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError, PermissionDeniedError
from app.core.logging import get_logger
from app.models import EmotionDiary, EmotionRecord
from app.repositories.diary_repository import DiaryRepository
from app.services import build_model, filter_payload, normalize_page
from app.services.emotion_service import EmotionService

logger = get_logger("app.services.diary")


class DiaryService:
    """情绪日记服务。"""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.diary_repo = DiaryRepository(db)
        self.emotion_service = EmotionService(db)

    # ---------- 内部工具 ----------
    @staticmethod
    def _is_admin(user) -> bool:
        return getattr(user, "role", None) == "admin"

    def _get_owned(self, user, diary_id: int):
        diary = self.diary_repo.get_by_id(diary_id)
        if diary is None:
            raise NotFoundError("日记不存在")
        if getattr(diary, "user_id", None) != getattr(user, "id", None) and not self._is_admin(user):
            raise PermissionDeniedError("无权访问该日记")
        return diary

    def _fill_emotion(self, data: dict) -> dict:
        """调用情绪分析补全缺失的情绪字段。"""
        text = " ".join(
            str(data.get(key) or "")
            for key in ("title", "content", "trigger_event")
            if data.get(key)
        ).strip()

        emotion_primary = (data.get("emotion_primary") or "").strip()
        if text and (not emotion_primary or not data.get("intensity")):
            try:
                result = self.emotion_service.analyze(text)
            except Exception as exc:  # 分析失败不影响日记保存
                logger.warning("日记情绪分析失败: %s", exc)
                result = None

            if result is not None:
                if not emotion_primary:
                    data["emotion_primary"] = getattr(result, "emotion", None)
                if not data.get("intensity"):
                    data["intensity"] = getattr(result, "intensity", None)
                if not data.get("stress_source"):
                    data["stress_source"] = getattr(result, "stress_source", None)
                if not data.get("support_need"):
                    data["support_need"] = getattr(result, "support_need", None)

        # emotion_primary / intensity 为非空字段，兜底赋值
        if not (data.get("emotion_primary") or "").strip():
            data["emotion_primary"] = "平静"
        if data.get("intensity") is None:
            data["intensity"] = 0.5
        return data

    def _save_emotion_record(self, user_id: int, diary, data: dict) -> None:
        """写入一条 source="diary" 的情绪记录。"""
        try:
            result = self.emotion_service.analyze(
                f"{data.get('title') or ''} {data.get('content') or ''}".strip()
            )
            self.emotion_service.save_record(
                user_id,
                result,
                source="diary",
                diary_id=getattr(diary, "id", None),
            )
        except Exception as exc:
            # 记录失败只写日志，不影响日记主流程
            self.db.rollback()
            logger.warning("写入日记情绪记录失败: %s", exc)

    # ---------- 增删改查 ----------
    def create(self, user, payload):
        """创建日记并同步情绪分析结果。"""
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        content = (data.get("content") or "").strip()
        if not content:
            raise BadRequestError("日记内容不能为空")
        data["content"] = content
        data["user_id"] = getattr(user, "id", None)
        if not (data.get("title") or "").strip():
            data["title"] = content[:20]
        if not data.get("diary_date"):
            data["diary_date"] = date.today()
        data = self._fill_emotion(data)

        diary = self.diary_repo.create(build_model(EmotionDiary, data))
        self._save_emotion_record(getattr(user, "id"), diary, data)
        return diary

    def list(
        self,
        user,
        page: int = 1,
        page_size: int = 10,
        emotion: Optional[str] = None,
        start_date=None,
        end_date=None,
    ):
        """分页查询日记，支持情绪与日期过滤。"""
        return normalize_page(
            self.diary_repo.list_by_user(
                getattr(user, "id"),
                page,
                page_size,
                emotion=emotion,
                start_date=start_date,
                end_date=end_date,
            )
        )

    def get(self, user, diary_id: int):
        """查询日记详情。"""
        return self._get_owned(user, diary_id)

    def update(self, user, diary_id: int, payload):
        """更新日记，内容变化时重新分析情绪。"""
        diary = self._get_owned(user, diary_id)
        data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else dict(payload or {})
        data = filter_payload(EmotionDiary, data)
        if not data:
            raise BadRequestError("没有可更新的字段")
        if "content" in data:
            data["content"] = (data.get("content") or "").strip()
            if not data["content"]:
                raise BadRequestError("日记内容不能为空")

        if data.get("content") or data.get("title") or data.get("trigger_event"):
            # 内容变化时重新分析，但保留用户显式传入的情绪字段
            analyzed = self._fill_emotion(
                {key: value for key, value in data.items() if key not in ("emotion_primary", "intensity")}
            )
            data.setdefault("emotion_primary", analyzed.get("emotion_primary"))
            data.setdefault("stress_source", analyzed.get("stress_source"))
            data.setdefault("support_need", analyzed.get("support_need"))
            data.setdefault("intensity", analyzed.get("intensity"))

        diary = self.diary_repo.update(diary, data)
        if "content" in data:
            self._save_emotion_record(getattr(user, "id"), diary, data)
        return diary

    def delete(self, user, diary_id: int) -> None:
        """删除日记，并清理由日记生成的情绪记录。

        emotion_records.diary_id 外键未配置级联删除，
        需先删除关联记录，否则触发完整性约束错误。
        """
        diary = self._get_owned(user, diary_id)
        self.db.query(EmotionRecord).filter(
            EmotionRecord.diary_id == diary_id
        ).delete(synchronize_session=False)
        self.diary_repo.delete(diary)
