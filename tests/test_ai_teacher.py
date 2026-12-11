def test_teacher_ai_class_insight(client, ht):
    d = client.get("/api/admin/classes", headers=ht).json()["items"]
    cid = d[0]["id"]
    r = client.get(f"/api/admin/ai/class/{cid}", headers=ht)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["summary"] and body["suggestions"] and body.get("progress_hint")
    assert "stats" in body and "risks" in body


def test_teacher_ai_review(client, ht):
    r = client.post("/api/admin/ai/review", headers=ht, json={
        "task_title": "实验一", "content": "完成依赖扫描，结果见截图，数据正常",
        "attachment_name": "demo.pdf"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert 0 <= d["score"] <= 100
    assert d["grade"] and d["comments"] and d["next_step"]


def test_teacher_ai_course_cover(client, ht):
    r = client.post("/api/admin/ai/course-cover", headers=ht, json={
        "title": "openEuler 系统管理", "domain": "系统", "level": "入门"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["subtitle"] and d["summary"] and len(d["outcomes"]) == 3


def test_teacher_ai_forbidden_for_student(client, h1):
    assert client.post("/api/admin/ai/review", headers=h1, json={"content": "x"}).status_code == 403
