"""测试辅助函数。"""
import uuid

from fastapi.testclient import TestClient


def register_and_login(client: TestClient, username: str | None = None, password: str = "Test@123456") -> tuple[str, dict]:
    """注册一个新用户并登录,返回 (token, headers)。"""
    name = username or f"test_{uuid.uuid4().hex[:8]}"
    resp = client.post("/api/v1/auth/register", json={"username": name, "password": password, "nickname": name})
    assert resp.status_code == 200, resp.text
    resp = client.post("/api/v1/auth/login", json={"username": name, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["data"]["token"]
    return name, {"Authorization": f"Bearer {token}"}


def login(client: TestClient, username: str, password: str) -> dict:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['data']['token']}"}


def alice_headers(client: TestClient) -> dict:
    return login(client, "alice", "Alice@123")


def bob_headers(client: TestClient) -> dict:
    return login(client, "bob", "Bob@123")


def admin_headers(client: TestClient) -> dict:
    return login(client, "admin", "Admin@123")
