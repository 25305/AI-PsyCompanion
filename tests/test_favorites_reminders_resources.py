"""收藏、提醒、心理资源接口测试(任务 3-06,含管理端权限)。"""
from .utils import admin_headers, register_and_login


class TestFavorites:
    def test_favorite_message_and_cancel(self, client):
        _, headers = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=headers).json()["data"]["id"]
        mid = client.post(
            f"/api/v1/sessions/{sid}/messages", json={"content": "值得收藏的回复"}, headers=headers
        ).json()["data"]["id"]
        resp = client.post(
            "/api/v1/favorites", json={"favorite_type": "message", "target_id": mid}, headers=headers
        )
        assert resp.status_code == 200
        # 重复收藏冲突
        resp = client.post(
            "/api/v1/favorites", json={"favorite_type": "message", "target_id": mid}, headers=headers
        )
        assert resp.status_code == 409
        # 列表
        data = client.get("/api/v1/favorites", headers=headers).json()["data"]
        assert data["total"] == 1
        assert data["list"][0]["target"]["excerpt"].startswith("值得收藏")
        # 取消
        resp = client.request(
            "DELETE",
            "/api/v1/favorites",
            json={"favorite_type": "message", "target_id": mid},
            headers=headers,
        )
        assert resp.status_code == 200
        assert client.get("/api/v1/favorites", headers=headers).json()["data"]["total"] == 0

    def test_favorite_others_message_rejected(self, client):
        _, a = register_and_login(client)
        _, b = register_and_login(client)
        sid = client.post("/api/v1/sessions", json={}, headers=a).json()["data"]["id"]
        mid = client.post(f"/api/v1/sessions/{sid}/messages", json={"content": "x"}, headers=a).json()["data"]["id"]
        # b 无法收藏 a 的消息(越权 404,且不泄露存在性)
        resp = client.post(
            "/api/v1/favorites", json={"favorite_type": "message", "target_id": mid}, headers=b
        )
        assert resp.status_code == 404

    def test_favorite_resource(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/favorites", json={"favorite_type": "resource", "target_id": 1}, headers=headers
        )
        assert resp.status_code == 200
        # 下架资源不可收藏
        resp = client.post(
            "/api/v1/favorites", json={"favorite_type": "resource", "target_id": 99999}, headers=headers
        )
        assert resp.status_code == 404

    def test_invalid_type(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/favorites", json={"favorite_type": "hacker", "target_id": 1}, headers=headers
        )
        assert resp.status_code == 400


class TestReminders:
    def test_crud(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/reminders",
            json={"title": "吃药", "remind_at": "2026-12-25 10:00:00", "repeat_type": "daily"},
            headers=headers,
        )
        assert resp.status_code == 200
        rid = resp.json()["data"]["id"]
        assert resp.json()["data"]["status"] == 1
        resp = client.put(
            f"/api/v1/reminders/{rid}", json={"status": 0, "title": "吃药(已完成)"}, headers=headers
        )
        assert resp.json()["data"]["status"] == 0
        assert client.get("/api/v1/reminders", params={"status": 1}, headers=headers).json()["data"]["total"] == 0
        assert client.delete(f"/api/v1/reminders/{rid}", headers=headers).status_code == 200

    def test_bad_time_format(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/reminders", json={"title": "x", "remind_at": "明天早上"}, headers=headers
        )
        assert resp.status_code == 400

    def test_bad_repeat_type(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/reminders",
            json={"title": "x", "remind_at": "2026-12-25 10:00:00", "repeat_type": "yearly"},
            headers=headers,
        )
        assert resp.status_code == 400

    def test_cross_user_404(self, client):
        _, a = register_and_login(client)
        _, b = register_and_login(client)
        rid = client.post(
            "/api/v1/reminders", json={"title": "x", "remind_at": "2026-12-25 10:00:00"}, headers=a
        ).json()["data"]["id"]
        assert client.put(f"/api/v1/reminders/{rid}", json={"status": 0}, headers=b).status_code == 404
        assert client.delete(f"/api/v1/reminders/{rid}", headers=b).status_code == 404


class TestResources:
    def test_list_and_detail(self, client):
        _, headers = register_and_login(client)
        resp = client.get("/api/v1/resources", headers=headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total"] >= 8  # 种子资源
        assert all(r["status"] == 1 for r in data["list"])  # 普通用户只见上架
        rid = data["list"][0]["id"]
        detail = client.get(f"/api/v1/resources/{rid}", headers=headers).json()["data"]
        assert "content" in detail

    def test_category_filter(self, client):
        _, headers = register_and_login(client)
        resp = client.get("/api/v1/resources", params={"category": "科普文章"}, headers=headers)
        assert all(r["category"] == "科普文章" for r in resp.json()["data"]["list"])

    def test_admin_create_update_delete(self, client):
        headers = admin_headers(client)
        resp = client.post(
            "/api/v1/admin/resources",
            json={"title": "新资源", "category": "科普文章", "content": "内容", "status": 1},
            headers=headers,
        )
        assert resp.status_code == 200
        rid = resp.json()["data"]["id"]
        # 下架
        resp = client.put(f"/api/v1/admin/resources/{rid}", json={"status": 0}, headers=headers)
        assert resp.json()["data"]["status"] == 0
        # 下架后普通用户不可见
        user, uh = register_and_login(client)
        assert client.get(f"/api/v1/resources/{rid}", headers=uh).status_code == 404
        assert client.delete(f"/api/v1/admin/resources/{rid}", headers=headers).status_code == 200

    def test_admin_endpoints_require_admin(self, client):
        _, headers = register_and_login(client)  # 普通用户
        resp = client.post(
            "/api/v1/admin/resources", json={"title": "x", "category": "y"}, headers=headers
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == 40301
        assert client.put("/api/v1/admin/resources/1", json={"status": 0}, headers=headers).status_code == 403
        assert client.delete("/api/v1/admin/resources/1", headers=headers).status_code == 403
