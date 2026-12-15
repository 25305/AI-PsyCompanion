"""认证与健康检查接口集成测试。"""

API = "/api/v1"
PASSWORD = "Passw0rd123"


def _register(client, username: str, password: str = PASSWORD, **extra):
    payload = {"username": username, "password": password}
    payload.update(extra)
    return client.post(f"{API}/auth/register", json=payload)


def _login(client, username: str, password: str = PASSWORD):
    return client.post(f"{API}/auth/login", json={"username": username, "password": password})


def test_root_health(client):
    """根路径健康检查。"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "ai-emotion-companion"}


def test_v1_health(client):
    """带版本前缀的健康检查。"""
    response = client.get(f"{API}/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "ai-emotion-companion"


def test_register_success(client):
    """注册成功后返回用户信息，角色默认 student。"""
    response = _register(client, "stu_zhang", nickname="小张")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["username"] == "stu_zhang"
    assert body["data"]["nickname"] == "小张"
    assert body["data"]["role"] == "student"
    assert body["data"]["status"] == 1


def test_register_duplicate_username_conflict(client):
    """重复注册同一用户名返回 409。"""
    assert _register(client, "stu_dup").status_code == 200
    response = _register(client, "stu_dup")
    assert response.status_code == 409
    assert response.json()["code"] == 40901


def test_register_short_password_rejected(client):
    """密码长度不足 6 位被参数校验拦截。"""
    response = _register(client, "stu_short", password="123")
    assert response.status_code == 422


def test_login_success_returns_token(client):
    """登录成功返回 token 与用户信息。"""
    _register(client, "stu_login")
    response = _login(client, "stu_login")
    assert response.status_code == 200
    data = response.json()["data"]
    assert isinstance(data["token"], str) and data["token"]
    assert data["tokenType"] == "Bearer"
    assert data["expiresIn"] > 0
    assert data["user"]["username"] == "stu_login"


def test_login_wrong_password_fails(client):
    """密码错误返回 401 且 code 为 40101。"""
    _register(client, "stu_wrong")
    response = _login(client, "stu_wrong", password="WrongPassw0rd")
    assert response.status_code == 401
    assert response.json()["code"] == 40101


def test_me_requires_token(client):
    """未携带令牌访问 /auth/me 返回 401。"""
    response = client.get(f"{API}/auth/me")
    assert response.status_code == 401
    assert response.json()["code"] == 40101


def test_me_returns_current_user(client, auth_headers):
    """携带令牌可获取当前用户。"""
    response = client.get(f"{API}/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["data"]["username"].startswith("stu_")


def test_change_password(client, auth_headers):
    """修改密码后旧密码失效、新密码可登录。"""
    username = client.get(f"{API}/auth/me", headers=auth_headers).json()["data"]["username"]

    response = client.put(
        f"{API}/auth/password",
        headers=auth_headers,
        json={"oldPassword": PASSWORD, "newPassword": "NewPassw0rd456"},
    )
    assert response.status_code == 200
    assert response.json()["code"] == 0

    assert _login(client, username, "NewPassw0rd456").status_code == 200
    assert _login(client, username, PASSWORD).status_code == 401


def test_logout(client, auth_headers):
    """登出接口需要登录态并返回成功。"""
    response = client.post(f"{API}/auth/logout", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["code"] == 0
