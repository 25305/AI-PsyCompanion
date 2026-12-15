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
