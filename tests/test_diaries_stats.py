"""情绪日记、情绪记录与统计接口测试(任务 3-05)。"""
from .utils import alice_headers, register_and_login

DIARY = {"title": "今天", "content": "有点焦虑,但完成了作业。", "mood_type": "anxious", "mood_intensity": 6, "weather": "多云"}


class TestDiaries:
    def test_create_and_get(self, client):
        _, headers = register_and_login(client)
        resp = client.post("/api/v1/diaries", json=DIARY, headers=headers)
        assert resp.status_code == 200
        did = resp.json()["data"]["id"]
        resp = client.get(f"/api/v1/diaries/{did}", headers=headers)
        assert resp.json()["data"]["mood_type"] == "anxious"

    def test_invalid_mood_type(self, client):
        _, headers = register_and_login(client)
        resp = client.post("/api/v1/diaries", json={**DIARY, "mood_type": "excited"}, headers=headers)
        assert resp.status_code == 400

    def test_intensity_out_of_range(self, client):
        _, headers = register_and_login(client)
        assert client.post("/api/v1/diaries", json={**DIARY, "mood_intensity": 11}, headers=headers).status_code == 400
        assert client.post("/api/v1/diaries", json={**DIARY, "mood_intensity": 0}, headers=headers).status_code == 400

    def test_empty_content_rejected(self, client):
        _, headers = register_and_login(client)
        assert client.post("/api/v1/diaries", json={**DIARY, "content": ""}, headers=headers).status_code == 400

    def test_filter_by_date_and_mood(self, client):
        _, headers = register_and_login(client)
        client.post("/api/v1/diaries", json=DIARY, headers=headers)
        client.post("/api/v1/diaries", json={**DIARY, "mood_type": "happy"}, headers=headers)
        resp = client.get("/api/v1/diaries", params={"mood_type": "anxious"}, headers=headers)
        assert resp.json()["data"]["total"] == 1
        resp = client.get("/api/v1/diaries", params={"start_date": "2099-01-01"}, headers=headers)
        assert resp.json()["data"]["total"] == 0
        resp = client.get("/api/v1/diaries", params={"start_date": "bad-date"}, headers=headers)
        assert resp.status_code == 400

    def test_update_and_delete(self, client):
        _, headers = register_and_login(client)
        did = client.post("/api/v1/diaries", json=DIARY, headers=headers).json()["data"]["id"]
        resp = client.put(
            f"/api/v1/diaries/{did}", json={"content": "改过的内容", "mood_intensity": 3}, headers=headers
        )
        assert resp.json()["data"]["mood_intensity"] == 3
        assert client.delete(f"/api/v1/diaries/{did}", headers=headers).status_code == 200
        assert client.get(f"/api/v1/diaries/{did}", headers=headers).status_code == 404

    def test_cross_user_404(self, client):
        _, a = register_and_login(client)
        _, b = register_and_login(client)
        did = client.post("/api/v1/diaries", json=DIARY, headers=a).json()["data"]["id"]
        assert client.get(f"/api/v1/diaries/{did}", headers=b).status_code == 404
        assert client.put(f"/api/v1/diaries/{did}", json={"content": "x"}, headers=b).status_code == 404
        assert client.delete(f"/api/v1/diaries/{did}", headers=b).status_code == 404


class TestMoodRecords:
    def test_quick_record(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/mood-records",
            json={"mood_type": "calm", "mood_intensity": 4, "note": "午休后"},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["mood_type"] == "calm"

    def test_record_with_custom_time(self, client):
        _, headers = register_and_login(client)
        resp = client.post(
            "/api/v1/mood-records",
            json={"mood_type": "happy", "mood_intensity": 7, "recorded_at": "2026-12-01T09:30:00"},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["recorded_at"].startswith("2026-12-01 09:30")

    def test_list_records(self, client):
        _, headers = register_and_login(client)
        client.post("/api/v1/mood-records", json={"mood_type": "sad", "mood_intensity": 5}, headers=headers)
        resp = client.get("/api/v1/mood-records", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) >= 1


class TestStats:
    def test_weekly_shape(self, client):
        _, headers = register_and_login(client)
        client.post("/api/v1/diaries", json=DIARY, headers=headers)
        resp = client.get("/api/v1/stats/weekly", params={"weeks": 4}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["unit"] == "week"
        assert len(data["buckets"]) >= 4
        last = data["buckets"][-1]
        assert "avg_intensity" in last and "count" in last and "mood_distribution" in last
        assert last["count"] >= 1

    def test_monthly_shape(self, client):
        _, headers = register_and_login(client)
        resp = client.get("/api/v1/stats/monthly", params={"months": 3}, headers=headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["unit"] == "month"
        assert len(data["buckets"]) >= 3

    def test_weeks_bounds(self, client):
        _, headers = register_and_login(client)
        assert client.get("/api/v1/stats/weekly", params={"weeks": 0}, headers=headers).status_code == 400
        assert client.get("/api/v1/stats/weekly", params={"weeks": 999}, headers=headers).status_code == 400

    def test_seed_user_stats(self, client):
        # 种子用户 alice 有 10 条日记、6 条记录,统计应有数据
        resp = client.get("/api/v1/stats/weekly", params={"weeks": 12}, headers=alice_headers(client))
        data = resp.json()["data"]
        total = sum(b["count"] for b in data["buckets"])
        assert total >= 10
