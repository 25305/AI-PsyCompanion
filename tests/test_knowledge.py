"""知识库检索与管理接口测试(任务 3-08/3-09/3-10)。"""
import io

from .utils import admin_headers, register_and_login

LONG_TXT = "睡眠与心理健康。" * 40  # ~320 字,会切成 1 片


class TestSearch:
    def test_search_returns_fixed_fields(self, client):
        _, headers = register_and_login(client)
        resp = client.get(
            "/api/v1/knowledge/search", params={"q": "最近总是失眠,有什么办法改善睡眠?"}, headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["fallback"] is False
        assert data["total"] >= 1
        r = data["results"][0]
        # 检索接口返回字段固定为 title、content、score、source(任务书约定)
        for field in ("title", "content", "score", "source"):
            assert field in r
        assert "睡眠与心理健康" in [x["title"] for x in data["results"]]

    def test_search_topk_and_threshold(self, client):
        _, headers = register_and_login(client)
        resp = client.get(
            "/api/v1/knowledge/search", params={"q": "考试紧张怎么办", "top_k": 3, "threshold": 0.5}, headers=headers
        )
        assert len(resp.json()["data"]["results"]) <= 3

    def test_search_fallback_on_unrelated(self, client):
        _, headers = register_and_login(client)
        resp = client.get(
            "/api/v1/knowledge/search", params={"q": "NBA总决赛几点开始"}, headers=headers
        )
        data = resp.json()["data"]
        assert data["fallback"] is True
        assert data["total"] == 0
        assert data["fallback_tip"]  # 无命中返回兜底提示而不编造

    def test_search_requires_auth(self, client):
        assert client.get("/api/v1/knowledge/search", params={"q": "失眠"}).status_code == 401

    def test_search_empty_query_rejected(self, client):
        _, headers = register_and_login(client)
        assert client.get("/api/v1/knowledge/search", params={"q": ""}, headers=headers).status_code == 400


class TestUpload:
    def test_upload_txt_doc(self, client, clean_index):
        headers = admin_headers(client)
        content = (LONG_TXT + "测试文档内容,用于验证上传解析与入库流程。") * 3
        resp = client.post(
            "/api/v1/knowledge/docs",
            files={"file": ("测试文档.txt", io.BytesIO(content.encode("utf-8")), "text/plain")},
            headers=headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert data["status"] == "ready"  # 解析状态
        assert data["chunk_count"] >= 1
        assert data["file_name"] == "测试文档.txt"
        # 上传后可检索到
        uid, uh = register_and_login(client)
        resp = client.get(
            "/api/v1/knowledge/search", params={"q": "测试文档内容"}, headers=uh
        )
        assert any(r["title"] == "测试文档" for r in resp.json()["data"]["results"])

    def test_upload_markdown_doc(self, client, clean_index):
        headers = admin_headers(client)
        md = "# 标题\n\n这是 markdown 知识文档的正文部分,讲解情绪日记的写法。\n\n- 要点一\n- 要点二\n"
        resp = client.post(
            "/api/v1/knowledge/docs",
            files={"file": ("说明.md", io.BytesIO(md.encode("utf-8")), "text/markdown")},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "ready"

    def test_upload_rejected_format(self, client):
        headers = admin_headers(client)
        resp = client.post(
            "/api/v1/knowledge/docs",
            files={"file": ("evil.exe", io.BytesIO(b"MZ..."), "application/octet-stream")},
            headers=headers,
        )
        assert resp.status_code == 415

    def test_upload_too_large(self, client, monkeypatch):
        from app import config

        headers = admin_headers(client)
        monkeypatch.setattr(config.settings, "upload_max_size_mb", 1)
        resp = client.post(
            "/api/v1/knowledge/docs",
            files={"file": ("big.txt", io.BytesIO(b"a" * (1024 * 1024 + 10)), "text/plain")},
            headers=headers,
        )
        assert resp.status_code == 413

    def test_upload_requires_admin(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/knowledge/docs",
            files={"file": ("x.txt", io.BytesIO(b"hello"), "text/plain")},
            headers=headers,
        )
        assert resp.status_code == 403

    def test_upload_empty_file(self, client):
        headers = admin_headers(client)
        resp = client.post(
            "/api/v1/knowledge/docs",
            files={"file": ("empty.txt", io.BytesIO(b"   "), "text/plain")},
            headers=headers,
        )
        assert resp.status_code == 400


class TestManage:
    def test_list_docs_requires_admin(self, client):
        _, headers = register_and_login(client)
        assert client.get("/api/v1/knowledge/docs", headers=headers).status_code == 403

    def test_list_and_detail(self, client):
        headers = admin_headers(client)
        resp = client.get("/api/v1/knowledge/docs", params={"page_size": 100}, headers=headers)
        data = resp.json()["data"]
        assert data["total"] >= 32  # 种子资料不少于 30 篇(验收标准 4)
        assert all(d["status"] == "ready" for d in data["list"])
        # 解析状态查询
        did = data["list"][0]["id"]
        detail = client.get(f"/api/v1/knowledge/docs/{did}", headers=headers).json()["data"]
        assert detail["chunk_count"] >= 1

    def test_delete_doc(self, client, clean_index):
        headers = admin_headers(client)
        resp = client.post(
            "/api/v1/knowledge/docs",
            files={"file": ("待删除.txt", io.BytesIO("内容".encode()), "text/plain")},
            headers=headers,
        )
        did = resp.json()["data"]["id"]
        assert client.delete(f"/api/v1/knowledge/docs/{did}", headers=headers).status_code == 200
        assert client.get(f"/api/v1/knowledge/docs/{did}", headers=headers).status_code == 404

    def test_rebuild_all_idempotent(self, client, clean_index):
        headers = admin_headers(client)
        resp = client.post("/api/v1/knowledge/rebuild", headers=headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total"] >= 32 and data["ready"] >= 32 and data["failed"] == 0
        # 重复执行不产生重复切片
        resp2 = client.post("/api/v1/knowledge/rebuild", headers=headers)
        assert resp2.json()["data"]["total"] == data["total"]
