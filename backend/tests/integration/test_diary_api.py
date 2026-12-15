"""情绪日记接口集成测试：自动情绪分析、列表筛选与权限隔离。"""

API = "/api/v1/diaries"
DIARY_DATE = "2026-12-15"


def _create_diary(client, headers, payload: dict) -> dict:
    body = {"diaryDate": DIARY_DATE}
    body.update(payload)
    response = client.post(API, headers=headers, json=body)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_create_diary_auto_analyze_emotion(client, auth_headers):
    """不传 emotionPrimary 时后端自动分析情绪。"""
    data = _create_diary(
        client,
        auth_headers,
        {
            "title": "考试周",
            "content": "我对考试非常焦虑，很紧张，总是担心考不好，心里很不安",
        },
    )
    assert data["id"] > 0
    assert data["emotionPrimary"] == "焦虑"
    assert 0.0 <= data["intensity"] <= 1.0
    assert data["userId"] > 0
    assert data["diaryDate"] == DIARY_DATE


def test_create_diary_keeps_given_emotion(client, auth_headers):
    """显式传入 emotionPrimary 时以用户输入为准。"""
    data = _create_diary(
        client,
        auth_headers,
        {"title": "和朋友出去玩", "content": "今天和朋友出去玩，很开心", "emotionPrimary": "开心"},
    )
    assert data["emotionPrimary"] == "开心"


def test_list_diaries_and_filter_by_emotion(client, auth_headers):
    """列表支持分页字段，并可按主情绪筛选。"""
    _create_diary(
        client,
        auth_headers,
        {"title": "焦虑的一天", "content": "很焦虑，很紧张，一直担心，心里不安"},
    )
    _create_diary(
        client,
        auth_headers,
        {"title": "开心的一天", "content": "今天很顺利", "emotionPrimary": "开心"},
    )

    response = client.get(API, headers=auth_headers, params={"page": 1, "pageSize": 10})
    assert response.status_code == 200
    data = response.json()["data"]
    assert set(data) == {"list", "total", "page", "pageSize"}
    assert data["total"] == 2

    filtered = client.get(API, headers=auth_headers, params={"emotion": "开心"})
    assert filtered.status_code == 200
    filtered_data = filtered.json()["data"]
    assert filtered_data["total"] == 1
    assert filtered_data["list"][0]["emotionPrimary"] == "开心"


def test_get_diary_detail(client, auth_headers):
    """查询日记详情。"""
    created = _create_diary(
        client, auth_headers, {"title": "深夜随笔", "content": "有点孤单，想找人说说话"}
    )
    response = client.get(f"{API}/{created['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["data"]["title"] == "深夜随笔"


def test_update_diary(client, auth_headers):
    """更新日记标题与内容。"""
    created = _create_diary(
        client, auth_headers, {"title": "旧标题", "content": "最近压力很大"}
    )
    response = client.put(
        f"{API}/{created['id']}",
        headers=auth_headers,
        json={"title": "新标题", "content": "最近压力很大，但我开始做呼吸练习了"},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["title"] == "新标题"
    assert "呼吸练习" in data["content"]


def test_delete_diary(client, auth_headers):
    """删除日记后再查询返回 404。"""
    created = _create_diary(client, auth_headers, {"title": "待删除", "content": "随便写点"})
    assert client.delete(f"{API}/{created['id']}", headers=auth_headers).status_code == 200

    response = client.get(f"{API}/{created['id']}", headers=auth_headers)
    assert response.status_code == 404


def test_diary_requires_login(client):
    """未登录访问日记接口返回 401。"""
    assert client.get(API).status_code == 401
    assert client.post(API, json={"title": "t", "content": "c", "diaryDate": DIARY_DATE}).status_code == 401


def test_cross_user_diary_access_denied(client, auth_headers, register_user):
    """越权访问他人日记被拒绝。"""
    created = _create_diary(client, auth_headers, {"title": "私密日记", "content": "不想被看到"})
    other = register_user()

    assert client.get(f"{API}/{created['id']}", headers=other["headers"]).status_code == 403
    assert (
        client.put(
            f"{API}/{created['id']}", headers=other["headers"], json={"title": "篡改"}
        ).status_code
        == 403
    )
    assert client.delete(f"{API}/{created['id']}", headers=other["headers"]).status_code == 403
