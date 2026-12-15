"""知识库接口集成测试：文档管理权限、索引重建与检索降级。"""

API = "/api/v1/knowledge"

DOCUMENT_PAYLOAD = {
    "title": "考试焦虑自助手册",
    "source": "exam_anxiety.md",
    "category": "exam",
    "content": (
        "考试焦虑时可以先做呼吸放松：用鼻子吸气四秒，屏息七秒，再用嘴缓慢呼气八秒。"
        "如果焦虑持续影响睡眠，建议预约学校心理中心的咨询师聊一聊。"
    ),
}


def _create_document(client, admin_headers) -> dict:
    response = client.post(f"{API}/documents", headers=admin_headers, json=DOCUMENT_PAYLOAD)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_student_cannot_list_documents(client, auth_headers):
    """普通学生访问文档列表被拒绝（403）。"""
    response = client.get(f"{API}/documents", headers=auth_headers)
    assert response.status_code == 403
    assert response.json()["code"] == 40301


def test_documents_list_requires_login(client):
    """未登录访问文档列表返回 401。"""
    assert client.get(f"{API}/documents").status_code == 401


def test_admin_create_and_list_documents(client, admin_headers):
    """管理员可创建文档并分页查询。"""
    created = _create_document(client, admin_headers)
    assert created["id"] > 0
    assert created["title"] == DOCUMENT_PAYLOAD["title"]
    assert created["source"] == DOCUMENT_PAYLOAD["source"]
    assert created["category"] == "exam"

    response = client.get(
        f"{API}/documents", headers=admin_headers, params={"page": 1, "pageSize": 10}
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert set(data) == {"list", "total", "page", "pageSize"}
    assert data["total"] == 1
    assert data["list"][0]["title"] == DOCUMENT_PAYLOAD["title"]


def test_student_cannot_create_document(client, auth_headers):
    """普通学生不能创建文档。"""
    response = client.post(f"{API}/documents", headers=auth_headers, json=DOCUMENT_PAYLOAD)
    assert response.status_code == 403


def test_admin_delete_document(client, admin_headers):
    """管理员删除文档后列表为空。"""
    created = _create_document(client, admin_headers)
    assert (
        client.delete(f"{API}/documents/{created['id']}", headers=admin_headers).status_code == 200
    )

    listing = client.get(f"{API}/documents", headers=admin_headers)
    assert listing.json()["data"]["total"] == 0


def test_rebuild_returns_documents_and_chunks(client, admin_headers):
    """重建索引返回 documents / chunks 字段。"""
    response = client.post(f"{API}/rebuild", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert {"documents", "chunks"} <= set(data)
    assert isinstance(data["documents"], int)
    assert isinstance(data["chunks"], int)


def test_rebuild_requires_admin(client, auth_headers):
    """普通学生不能重建索引。"""
    assert client.post(f"{API}/rebuild", headers=auth_headers).status_code == 403


def test_search_without_embedding_key_returns_200(client, auth_headers, admin_headers):
    """未配置 Embedding 密钥时检索不报错，按关键词降级召回。"""
    _create_document(client, admin_headers)

    response = client.post(
        f"{API}/search", headers=auth_headers, json={"query": "考试焦虑怎么办"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert isinstance(body["data"], list)

    merged = "".join(item["content"] for item in body["data"])
    assert "焦虑" in merged
    assert {"title", "content", "score", "source"} <= set(body["data"][0])


def test_search_on_empty_knowledge_base_returns_empty_list(client, auth_headers):
    """空知识库检索返回空列表且状态码 200。"""
    response = client.post(
        f"{API}/search", headers=auth_headers, json={"query": "失眠怎么办"}
    )
    assert response.status_code == 200
    assert response.json()["data"] == []
