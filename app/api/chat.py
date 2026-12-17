"""最小对话接口(联调演示用,SSE 流式输出)。

- 默认离线模式:基于检索结果拼接待引用来源的引导回复,不依赖外部 LLM
- 配置 LLM_BASE_URL/LLM_API_KEY/LLM_MODEL 后自动切换为真实大模型流式对话
  (检索片段注入 system 提示词,回复要求引用知识库,禁止编造)
"""
import json

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DbSession

from ..config import settings
from ..core.deps import get_current_user
from ..database import SessionLocal, get_db
from ..models import Message, User
from ..rag.index import FALLBACK_TIP, knowledge_index
from .sessions import get_owned_session

router = APIRouter(prefix="/chat", tags=["对话"])

SYSTEM_PROMPT = (
    "你是校园心理陪伴助手,回答温和、共情、简洁。"
    "回答必须基于下方【知识库资料】,并在文末标注引用的资料标题;"
    "知识库中没有的内容,明确说明不知道并建议预约学校心理咨询中心,禁止编造专业建议。"
)


class ChatIn(BaseModel):
    session_id: int
    content: str = Field(min_length=1, max_length=2000)


def sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def offline_reply(query: str, results: list[dict], fallback: bool):
    """离线兜底回复:检索片段拼接 + 引用来源,不编造。"""
    if fallback:
        yield (
            f"关于「{query}」,我暂时没有在知识库中找到直接相关的专业内容。"
            "为了不给你不专业的建议,我不会随意编造。\n"
            "建议:1) 换一种说法再问我;2) 如需专业帮助,请联系学校心理健康教育与咨询中心预约面谈。"
        )
        return
    yield f"我根据心理知识库,为你整理了关于「{query}」的内容:\n\n"
    for i, r in enumerate(results[:3], 1):
        excerpt = r["content"][:200].replace("\n", " ")
        yield f"{i}.《{r['title']}》(来源:{r['source']})\n{excerpt}…\n\n"
    yield "以上内容均来自知识库资料,仅供参考。如果你需要更深入的交流,建议预约学校心理咨询中心的专业老师。"


def llm_stream(query: str, results: list[dict]):
    """真实大模型流式对话(OpenAI 兼容 /chat/completions,stream=True)。"""
    context = "\n\n".join(f"【{r['title']}】(来源:{r['source']})\n{r['content']}" for r in results)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + f"\n\n【知识库资料】\n{context}"},
        {"role": "user", "content": query},
    ]
    with httpx.Client(timeout=60) as client:
        with client.stream(
            "POST",
            f"{settings.llm_base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json={"model": settings.llm_model, "messages": messages, "stream": True},
        ) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line or not line.startswith("data:"):
                    continue
                payload = line[len("data:"):].strip()
                if payload == "[DONE]":
                    return
                try:
                    delta = json.loads(payload)["choices"][0]["delta"].get("content", "")
                except (KeyError, IndexError, json.JSONDecodeError):
                    continue
                if delta:
                    yield delta


@router.post("", summary="对话(SSE 流式)")
def chat(
    body: ChatIn,
    user: User = Depends(get_current_user),
    db: DbSession = Depends(get_db),
):
    s = get_owned_session(db, body.session_id, user)
    db.add(Message(session_id=s.id, user_id=user.id, role="user", content=body.content.strip()))
    db.commit()

    results, fallback = knowledge_index.search(body.content)
    citations = [
        {"title": r["title"], "source": r["source"], "score": r["score"]} for r in results
    ]
    use_llm = bool(settings.llm_base_url and settings.llm_api_key and settings.llm_model)

    def gen():
        db2 = SessionLocal()
        full_reply = ""
        message_id = None
        try:
            pieces = llm_stream(body.content, results) if use_llm else offline_reply(body.content, results, fallback)
            for piece in pieces:
                full_reply += piece
                yield sse({"type": "delta", "content": piece})
            assistant = Message(
                session_id=s.id,
                user_id=user.id,
                role="assistant",
                content=full_reply,
                referenced_chunks=citations if citations else None,
            )
            db2.add(assistant)
            db2.commit()
            db2.refresh(assistant)
            message_id = assistant.id
        except Exception as exc:  # 流中断也要尽量落库
            try:
                if full_reply:
                    assistant = Message(
                        session_id=s.id,
                        user_id=user.id,
                        role="assistant",
                        content=full_reply + f"\n\n[流式输出中断: {type(exc).__name__}]",
                        referenced_chunks=citations if citations else None,
                    )
                    db2.add(assistant)
                    db2.commit()
                    db2.refresh(assistant)
                    message_id = assistant.id
                yield sse({"type": "error", "message": f"生成失败: {type(exc).__name__}"})
            finally:
                db2.close()
            return
        db2.close()
        yield sse({"type": "done", "message_id": message_id, "citations": citations, "fallback": fallback})

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
