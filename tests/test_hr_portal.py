def _hr_token(client):
    r = client.post("/api/auth/login", json={"username": "hr01", "password": "Hr@2026"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def test_hr_can_view_students(client):
    r = client.get("/api/admin/students", headers=_hr_token(client))
    assert r.status_code == 200, r.text
    assert r.json()["items"]


def test_ai_recommend_courses_for_job(client):
    hr = _hr_token(client)
    comps = client.get("/api/admin/jobs", headers=hr).json()["competencies"]
    code = comps[0]["code"]
    r = client.post("/api/admin/jobs/ai-courses", headers=hr,
                    json={"competencies": [code]})
    assert r.status_code == 200, r.text
    assert r.json()["items"]


def test_hr_publish_job_with_courses(client, ht, ha):
    hr = _hr_token(client)
    courses = client.get("/api/courses").json()["items"]
    cid = courses[0]["id"]
    comps = client.get("/api/admin/jobs", headers=hr).json()["competencies"]
    r = client.post("/api/admin/jobs", headers=hr, json={
        "title": "HR 测试岗位", "company": "测试企业", "city": "深圳",
        "requirements": [{"code": comps[0]["code"], "required": 60}],
        "course_ids": [cid]})
    assert r.status_code == 201, r.text
    rows = client.get("/api/admin/jobs", headers=hr).json()["items"]
    row = next(x for x in rows if x["id"] == r.json()["id"])
    assert row["selected_courses"] and row["selected_courses"][0]["id"] == cid


def test_ai_screening_tracks(client):
    hr = _hr_token(client)
    d = client.get("/api/admin/ai-screening", headers=hr).json()
    assert len(d["items"]) >= 1
    row = d["items"][0]
    assert len(row["tracks"]) == 4
    assert row["decision"] in ("建议通过", "待定", "不通过")
    assert "interview" in row


def test_interview_direction(client, h1):
    r = client.post("/api/interview/start", headers=h1,
                    json={"direction": "computer_org"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert "计算机组成原理" in body["title"]


def test_interview_model_status(client, h1):
    d = client.get("/api/interview/model-status", headers=h1).json()
    assert "enabled" in d and "model" in d
    if not d["enabled"]:
        assert d["provider"] == "openai-compatible"


def test_hr_overview_is_recruiting(client):
    hr = _hr_token(client)
    d = client.get("/api/admin/hr-overview", headers=hr).json()
    assert set(d) == {"stats", "recent", "jobs"}
    assert "jobs" in d["stats"] and "applications" in d["stats"]


def test_applications_include_fit(client):
    import pytest
    hr = _hr_token(client)
    items = client.get("/api/admin/applications", headers=hr).json()["items"]
    if not items:
        pytest.skip("没有演示投递数据")
    row = items[0]
    assert "match" in row and "requirements" in row
    assert 0 <= row["match"] <= 100
    assert row["satisfied"] + (row["required"] - row["satisfied"]) >= 0


def test_hr_portal_pages_accessible(client):
    hr = _hr_token(client)
    for path in ("/api/admin/overview", "/api/admin/applications",
                 "/api/admin/students", "/api/admin/jobs"):
        r = client.get(path, headers=hr)
        assert r.status_code == 200, (path, r.text)


def test_hr_can_create_course(client):
    hr = _hr_token(client)
    r = client.post("/api/admin/courses", headers=hr, json={
        "title": "企业内训课程", "domain": "系统", "kind": "理论", "hours": 1,
        "chapters": [{"title": "第一章", "lessons": [
            {"title": "企业内训第一课", "kind": "doc", "duration_min": 10, "content": "内容"}]}]})
    assert r.status_code == 201, r.text
