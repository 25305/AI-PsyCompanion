"""会话与消息接口测试(任务 3-04):归属校验、分页、越权拒绝。"""
from .utils import alice_headers, bob_headers, register_and_login


class TestSessionCrud:
    def test_create_and_list(self, client):
        _, headers = register_and_login(client)
        resp = client.post("/api/v1/sessions", json={"title": "测试会话"}, headers=headers)
        assert resp.status_code == 200
        sid = resp.json()["data"]["id"]
        resp = client.get("/api/v1/sessions", headers=headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total"] >= 1
        assert "list" in data  # 列表接口统一 total/list
        assert any(s["id"] == sid for s in data["list"])

    def test_create_default_title(self, client):
        _, headers = register_and_login(client)
        resp = client.post("/api/v1/sessions", json={}, headers=headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["title"] == "新的对话"

    def test_create_invalid_type(self, client):
        _, headers = register_and_login(client)
        resp = client.post("/api/v1/sessions", json={"session_type": "weird"}, headers=headers)
        assert resp.status_code == 400

    def test_get_rename_delete(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={"title": "旧名"}, headers=headers).json()["data"]["id"]
        resp = client.put(f"/api/v1/sessions/{sid}", json={"title": "新名字"}, headers=headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["title"] == "新名字"
        assert client.get(f"/api/v1/sessions/{sid}", headers=headers).status_code == 200
        assert client.delete(f"/api/v1/sessions/{sid}", headers=headers).status_code == 200
        # 删除后不存在(自己的资源返回 404)
        assert client.get(f"/api/v1/sessions/{sid}", headers=headers).status_code == 404

    def test_rename_empty_rejected(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        resp = client.put(f"/api/v1/sessions/{sid}", json={"title": ""}, headers=headers)
        assert resp.status_code == 400


class TestMessages:
    def test_write_and_paginate(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        for i in range(5):
            resp = client.post(
                f"/api/v1/sessions/{sid}/messages",
                json={"content": f"第{i}条消息"},
                headers=headers,
            )
            assert resp.status_code == 200
        resp = client.get(
            f"/api/v1/sessions/{sid}/messages", params={"page": 1, "page_size": 3}, headers=headers
        )
        data = resp.json()["data"]
        assert data["total"] == 5
        assert len(data["list"]) == 3
        # 最新在前
        assert data["list"][0]["content"] == "第4条消息"

    def test_message_empty_rejected(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        resp = client.post(f"/api/v1/sessions/{sid}/messages", json={"content": ""}, headers=headers)
        assert resp.status_code == 400

    def test_invalid_role_rejected(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        resp = client.post(
            f"/api/v1/sessions/{sid}/messages", json={"content": "hi", "role": "system"}, headers=headers
        )
        assert resp.status_code == 400


class TestCrossUserAccess:
    """越权访问:一律 404,不泄露资源存在性(验收标准 2)。"""

    def test_cannot_read_others_session(self, client):
        _, alice = register_and_login(client)
        _, bob = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={"title": "alice 的会话"}, headers=alice).json()["data"]["id"]
        assert client.get(f"/api/v1/sessions/{sid}", headers=bob).status_code == 404
        assert client.put(f"/api/v1/sessions/{sid}", json={"title": "偷改"}, headers=bob).status_code == 404
        assert client.delete(f"/api/v1/sessions/{sid}", headers=bob).status_code == 404

    def test_cannot_write_message_to_others_session(self, client):
        _, alice = register_and_login(client)
        _, bob = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=alice).json()["data"]["id"]
        resp = client.post(
            f"/api/v1/sessions/{sid}/messages", json={"content": "入侵"}, headers=bob
        )
        assert resp.status_code == 404

    def test_list_only_own_sessions(self, client):
        _, alice = register_and_login(client)
        _, bob = register_and_login(client)
        sid_a = client.post("/api/v1/sessions", json={"title": "A"}, headers=alice).json()["data"]["id"]
        client.post("/api/v1/sessions", json={"title": "B"}, headers=bob)
        ids = [s["id"] for s in client.get("/api/v1/sessions", headers=alice).json()["data"]["list"]]
        assert sid_a in ids
        assert all(s != "B" for s in ids)

    def test_seed_cross_user(self, client):
        # alice 不能访问 bob 的种子会话(id=3)
        assert client.get("/api/v1/sessions/3", headers=alice_headers(client)).status_code == 404
        assert client.get("/api/v1/sessions/3", headers=bob_headers(client)).status_code == 200
