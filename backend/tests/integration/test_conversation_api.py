"""会话接口集成测试：增删改查、分页与权限隔离。"""

API = "/api/v1/conversations"


def _create_conversation(client, headers, title="焦虑疏导对话") -> dict:
    response = client.post(API, headers=headers, json={"title": title})
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_create_conversation(client, auth_headers):
    """创建会话返回默认字段。"""
    data = _create_conversation(client, auth_headers, "考前紧张怎么缓解")
    assert data["id"] > 0
    assert data["title"] == "考前紧张怎么缓解"
    assert data["type"] == "normal"
    assert data["status"] == 1
    assert data["messageCount"] == 0
    assert data["userId"] > 0


def test_create_conversation_without_title_uses_default(client, auth_headers):
    """不传标题时使用默认标题。"""
    response = client.post(API, headers=auth_headers, json={})
    assert response.status_code == 200
    assert response.json()["data"]["title"] == "新的对话"


def test_list_conversations_pagination(client, auth_headers):
    """列表返回 list/total/page/pageSize 四个分页字段。"""
    _create_conversation(client, auth_headers, "会话一")
    _create_conversation(client, auth_headers, "会话二")

    response = client.get(API, headers=auth_headers, params={"page": 1, "pageSize": 1})
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    data = body["data"]
    assert set(data) == {"list", "total", "page", "pageSize"}
    assert data["total"] == 2
    assert data["page"] == 1
    assert data["pageSize"] == 1
    assert len(data["list"]) == 1


def test_get_conversation_detail(client, auth_headers):
    """查询会话详情。"""
    created = _create_conversation(client, auth_headers, "失眠困扰")
    response = client.get(f"{API}/{created['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["data"]["title"] == "失眠困扰"


def test_rename_conversation(client, auth_headers):
    """重命名会话。"""
    created = _create_conversation(client, auth_headers)
    response = client.patch(
        f"{API}/{created['id']}", headers=auth_headers, json={"title": "重新命名"}
    )
    assert response.status_code == 200
    assert response.json()["data"]["title"] == "重新命名"


def test_delete_conversation(client, auth_headers):
    """删除会话后再查询返回 404。"""
    created = _create_conversation(client, auth_headers)
    assert client.delete(f"{API}/{created['id']}", headers=auth_headers).status_code == 200

    response = client.get(f"{API}/{created['id']}", headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["code"] == 40401


def test_conversation_requires_login(client):
    """未登录访问会话接口返回 401。"""
    assert client.get(API).status_code == 401
    assert client.post(API, json={"title": "未登录"}).status_code == 401


def test_cross_user_access_denied(client, auth_headers, register_user):
    """其他用户访问他人会话被拒绝（403），且列表互不可见。"""
    created = _create_conversation(client, auth_headers, "仅本人可见")
    other = register_user()

    detail = client.get(f"{API}/{created['id']}", headers=other["headers"])
    assert detail.status_code == 403

    listing = client.get(API, headers=other["headers"])
    assert listing.status_code == 200
    assert listing.json()["data"]["total"] == 0


def test_context_summary_when_history_exceeds_limit(db):
    """超过上下文窗口时，更早消息被压缩为摘要并写回 conversations.summary。"""
    from app.core.security import hash_password
    from app.models import Conversation, Message, User
    from app.services.chat_service import CONTEXT_MESSAGE_LIMIT, ChatService

    user = User(
        username="summary_user",
        password_hash=hash_password("Passw0rd123"),
        nickname="摘要测试",
        role="student",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    conversation = Conversation(user_id=user.id, title="长对话", type="normal", status=1)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    for index in range(CONTEXT_MESSAGE_LIMIT + 8):
        db.add(
            Message(
                conversation_id=conversation.id,
                role="user" if index % 2 == 0 else "assistant",
                content=f"第{index}条：最近因为考试很焦虑，晚上总是睡不着。",
            )
        )
    db.commit()
    db.refresh(conversation)

    history = ChatService(db)._load_history(conversation)
    db.refresh(conversation)

    # 1 条摘要 system 消息 + 最近 N 条对话
    assert len(history) == CONTEXT_MESSAGE_LIMIT + 1
    assert history[0]["role"] == "system"
    assert "早前对话摘要" in history[0]["content"]
    assert conversation.summary
    assert len(conversation.summary) <= 220
    # 最近一条消息必须原样保留
    assert "第" in history[-1]["content"]


def test_short_history_has_no_summary(db):
    """消息数未超过窗口时不做摘要，直接返回全部消息。"""
    from app.core.security import hash_password
    from app.models import Conversation, Message, User
    from app.services.chat_service import ChatService

    user = User(
        username="short_user",
        password_hash=hash_password("Passw0rd123"),
        nickname="短对话",
        role="student",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    conversation = Conversation(user_id=user.id, title="短对话", type="normal", status=1)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    db.add(Message(conversation_id=conversation.id, role="user", content="你好"))
    db.commit()
    db.refresh(conversation)

    history = ChatService(db)._load_history(conversation)
    assert len(history) == 1
    assert history[0] == {"role": "user", "content": "你好"}
    assert not conversation.summary


def test_chat_stream_emits_tool_and_error_events(client, auth_headers):
    """未配置模型时，SSE 仍按 tool / error / done 的固定事件格式输出。"""
    response = client.post(
        "/api/v1/chat/stream",
        headers=auth_headers,
        json={"content": "我特别紧张，想做个呼吸放松练习"},
    )
    assert response.status_code == 200
    body = response.text
    assert "event: tool" in body
    assert "event: error" in body
    assert "event: done" in body


def test_checkin_risk_level_saved_on_message(db, client, auth_headers):
    """高风险输入会把 risk_level 落到消息表，便于管理端危机筛查。"""
    from app.models import Message

    client.post(
        "/api/v1/chat/stream",
        headers=auth_headers,
        json={"content": "我不想活了"},
    )
    risky = db.query(Message).filter(Message.risk_level == "high").all()
    assert risky, "高风险消息应写入 risk_level"
    assert any("不想活" in (item.content or "") for item in risky)
