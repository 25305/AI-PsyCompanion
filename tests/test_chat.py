"""对话接口测试:SSE 流式输出、消息落库、越权拒绝。"""
import json

from .utils import register_and_login


def parse_sse(text: str) -> list[dict]:
    events = []
    for line in text.splitlines():
        if line.startswith("data: "):
            events.append(json.loads(line[len("data: "):]))
    return events


class TestChat:
    def test_chat_streams_and_persists(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={"title": "对话测试"}, headers=headers).json()["data"]["id"]
        resp = client.post(
            "/api/v1/chat",
            json={"session_id": sid, "content": "最近总是失眠,有什么办法改善睡眠?"},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/event-stream")
        events = parse_sse(resp.text)
        assert any(e["type"] == "delta" for e in events)
        done = [e for e in events if e["type"] == "done"]
        assert len(done) == 1
        assert done[0]["message_id"]
        # 引用来源字段
        assert any("睡眠" in c["title"] for c in done[0]["citations"])
        # 消息已落库(用户消息 + 助手消息)
        msgs = client.get(
            f"/api/v1/sessions/{sid}/messages", params={"page_size": 10}, headers=headers
        ).json()["data"]["list"]
        roles = sorted(m["role"] for m in msgs)
        assert roles == ["assistant", "user"]
        assistant = [m for m in msgs if m["role"] == "assistant"][0]
        assert assistant["referenced_chunks"]

    def test_chat_fallback_reply(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        resp = client.post(
            "/api/v1/chat", json={"session_id": sid, "content": "NBA总决赛几点开始?"}, headers=headers
        )
        assert resp.status_code == 200
        events = parse_sse(resp.text)
        done = [e for e in events if e["type"] == "done"][0]
        assert done["fallback"] is True
        assert done["citations"] == []
        full = "".join(e["content"] for e in events if e["type"] == "delta")
        assert "咨询中心" in full  # 兜底话术引导求助,不编造

    def test_chat_cross_user_session_404(self, client):
        _, a = register_and_login(client)
        _, b = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=a).json()["data"]["id"]
        resp = client.post("/api/v1/chat", json={"session_id": sid, "content": "你好"}, headers=b)
        assert resp.status_code == 404

    def test_chat_empty_content_rejected(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        assert client.post("/api/v1/chat", json={"session_id": sid, "content": ""}, headers=headers).status_code == 400
