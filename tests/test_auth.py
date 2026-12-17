"""鉴权接口测试(任务 3-03/3-10):正常、边界与异常分支。"""
import uuid

from .utils import register_and_login


def _uname() -> str:
    return f"u_{uuid.uuid4().hex[:10]}"


class TestRegister:
    def test_register_ok(self, client):
        name = _uname()
        resp = client.post(
            "/api/v1/auth/register",
            json={"username": name, "password": "Pass@1234", "nickname": "新同学"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["username"] == name
        assert "password" not in body["data"]  # 不泄露密码哈希

    def test_register_duplicate_username(self, client):
        name = _uname()
        payload = {"username": name, "password": "Pass@1234"}
        assert client.post("/api/v1/auth/register", json=payload).status_code == 200
        resp = client.post("/api/v1/auth/register", json=payload)
        assert resp.status_code == 409
        assert resp.json()["code"] == 40901  # 用户名唯一性校验

    def test_register_weak_password(self, client):
        # 纯数字、纯字母、过短均拒绝(密码强度校验)
        for pw in ["12345678", "abcdefgh", "abc123", "a1b2c3d4!"]:
            resp = client.post(
                "/api/v1/auth/register", json={"username": _uname(), "password": pw}
            )
            if pw in ("12345678", "abcdefgh", "abc123"):
                assert resp.status_code == 400, pw
            else:
                assert resp.status_code == 200, pw  # 8位以上含字母数字通过

    def test_register_invalid_username(self, client):
        for name in ["ab", "a" * 21, "含中文名字", "has space", "select*"]:
            resp = client.post(
                "/api/v1/auth/register", json={"username": name, "password": "Pass@1234"}
            )
            assert resp.status_code == 400, name

    def test_register_missing_fields(self, client):
        resp = client.post("/api/v1/auth/register", json={"username": _uname()})
        assert resp.status_code == 400
        assert resp.json()["code"] == 40001


class TestLoginLogout:
    def test_login_ok_returns_jwt(self, client):
        name, _ = register_and_login(client)
        assert name

    def test_login_wrong_password(self, client):
        name, _ = register_and_login(client)
        resp = client.post("/api/v1/auth/login", json={"username": name, "password": "Wrong@123"})
        assert resp.status_code == 401
        assert resp.json()["code"] == 40101

    def test_login_unknown_user(self, client):
        resp = client.post("/api/v1/auth/login", json={"username": _uname(), "password": "Pass@1234"})
        assert resp.status_code == 401

    def test_logout_blacklists_token(self, client):
        name, headers = register_and_login(client)
        assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
        # 退出后的 token 不可再使用
        resp = client.get("/api/v1/users/me", headers=headers)
        assert resp.status_code == 401
        assert resp.json()["code"] == 40103

    def test_seed_accounts_login(self, client):
        from .utils import admin_headers, alice_headers, bob_headers

        assert admin_headers(client)
        assert alice_headers(client)
        assert bob_headers(client)


class TestProfile:
    def test_get_me(self, client):
        name, headers = register_and_login(client)
        resp = client.get("/api/v1/users/me", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["username"] == name

    def test_update_nickname(self, client):
        _, headers = register_and_login(client)
        resp = client.put("/api/v1/users/me", json={"nickname": "新昵称"}, headers=headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["nickname"] == "新昵称"

    def test_update_empty_nickname_rejected(self, client):
        _, headers = register_and_login(client)
        resp = client.put("/api/v1/users/me", json={"nickname": "   "}, headers=headers)
        assert resp.status_code == 400

    def test_change_password(self, client):
        _, headers = register_and_login(client, password="Old@12345")
        resp = client.put(
            "/api/v1/users/me/password",
            json={"old_password": "Old@12345", "new_password": "New@12345"},
            headers=headers,
        )
        assert resp.status_code == 200

    def test_change_password_wrong_old(self, client):
        _, headers = register_and_login(client, password="Old@12345")
        resp = client.put(
            "/api/v1/users/me/password",
            json={"old_password": "Wrong@000", "new_password": "New@12345"},
            headers=headers,
        )
        assert resp.status_code == 401

    def test_missing_token_rejected(self, client):
        resp = client.get("/api/v1/users/me")
        assert resp.status_code == 401
