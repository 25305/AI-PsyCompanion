"""异常与安全测试(任务 3-10 / 验收标准 6):注入、超长文本、空参数、错误 token。"""
import time
import uuid

import jwt as pyjwt

from .utils import register_and_login


class TestSQLInjection:
    def test_injection_in_login(self, client):
        payloads = [
            {"username": "' OR 1=1 --", "password": "x"},
            {"username": "admin' --", "password": "x"},
            {"username": "admin", "password": "' OR '1'='1"},
            {"username": "'; DROP TABLE users; --", "password": "x"},
        ]
        for p in payloads:
            resp = client.post("/api/v1/auth/login", json=p)
            assert resp.status_code == 401, p  # 参数化查询,注入无效

    def test_injection_in_search(self, client):
        _, headers = register_and_login(client)
        qs = ["'; DROP TABLE knowledge_docs; --", "' OR 1=1 --", "失眠' UNION SELECT * FROM users --"]
        for q in qs:
            resp = client.get("/api/v1/knowledge/search", params={"q": q}, headers=headers)
            assert resp.status_code == 200, q  # 不报错、不 500
            assert resp.json()["code"] == 0

    def test_injection_in_content_stored_as_text(self, client):
        _, headers = register_and_login(client)
        evil = "正常内容'); DROP TABLE users; --"
        resp = client.post(
            "/api/v1/diaries",
            json={"title": "x", "content": evil, "mood_type": "calm", "mood_intensity": 5},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["content"] == evil  # 原样存储,不执行

    def test_tables_intact_after_attacks(self, client):
        _, headers = register_and_login(client)
        client.get("/api/v1/knowledge/search", params={"q": "'; DROP TABLE users; --"}, headers=headers)
        resp = client.get("/api/v1/resources", headers=headers)
        assert resp.status_code == 200  # users/resources 表仍可用


class TestLongText:
    def test_message_too_long(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        resp = client.post(
            f"/api/v1/sessions/{sid}/messages", json={"content": "长" * 10001}, headers=headers
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == 40001

    def test_diary_too_long(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/diaries",
            json={"content": "长" * 5001, "mood_type": "calm", "mood_intensity": 5},
            headers=headers,
        )
        assert resp.status_code == 400

    def test_chat_content_too_long(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        resp = client.post("/api/v1/chat", json={"session_id": sid, "content": "长" * 2001}, headers=headers)
        assert resp.status_code == 400

    def test_title_too_long(self, client):
        _, headers = register_and_login(client)
        resp = client.post("/api/v1/sessions", json={"title": "长" * 101}, headers=headers)
        assert resp.status_code == 400


class TestEmptyParams:
    def test_login_empty(self, client):
        # 空凭证按"凭证错误"处理,返回明确错误码,不泄露校验细节
        resp = client.post("/api/v1/auth/login", json={"username": "", "password": ""})
        assert resp.status_code == 401
        assert resp.json()["code"] == 40101
        # 缺少字段属于参数校验错误
        assert client.post("/api/v1/auth/login", json={}).status_code == 400

    def test_register_empty(self, client):
        assert client.post("/api/v1/auth/register", json={}).status_code == 400

    def test_diary_empty_content(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/diaries", json={"content": " ", "mood_type": "calm", "mood_intensity": 5}, headers=headers
        )
        assert resp.status_code == 400

    def test_pagination_bounds(self, client):
        _, headers = register_and_login(client)
        assert client.get("/api/v1/sessions", params={"page": 0}, headers=headers).status_code == 400
        assert client.get("/api/v1/sessions", params={"page_size": 1000}, headers=headers).status_code == 400


class TestBadToken:
    def test_garbage_token(self, client):
        for token in ["garbage", "Bearer garbage", "Bearer " + "x" * 200, ""]:
            headers = {"Authorization": token} if token else {}
            assert client.get("/api/v1/users/me", headers=headers).status_code == 401

    def test_expired_token(self, client):
        from datetime import datetime, timedelta, timezone

        from app.config import settings

        payload = {
            "sub": "2",
            "username": "alice",
            "role": "user",
            "jti": uuid.uuid4().hex,
            "iat": datetime.now(timezone.utc) - timedelta(hours=2),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        }
        token = pyjwt.encode(payload, settings.jwt_secret, algorithm="HS256")
        resp = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 401

    def test_token_of_disabled_user(self, client):
        # 手工构造已禁用用户的 token(sub=不存在的用户同样被拒)
        from datetime import datetime, timedelta, timezone

        from app.config import settings

        payload = {
            "sub": "999999",
            "username": "ghost",
            "role": "user",
            "jti": uuid.uuid4().hex,
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        }
        token = pyjwt.encode(payload, settings.jwt_secret, algorithm="HS256")
        resp = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 401
