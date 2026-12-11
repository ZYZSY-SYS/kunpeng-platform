def test_classes_and_detail(client, ht):
    d = client.get("/api/admin/classes", headers=ht).json()
    assert len(d["items"]) >= 2
    kinds = {x["kind"] for x in d["items"]}
    assert {"social", "campus"} <= kinds
    cid = d["items"][0]["id"]
    detail = client.get(f"/api/admin/classes/{cid}", headers=ht).json()
    assert "members" in detail and "tasks" in detail
    assert detail["class"]["name"]


def test_create_class_and_publish_task(client, ht, h1):
    r = client.post("/api/admin/classes", headers=ht, json={
        "name": "测试班·社会", "kind": "social", "course_id": None})
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    t = client.post(f"/api/admin/classes/{cid}/tasks", headers=ht, json={
        "title": "班级任务：提交第 1 周作业", "due_date": "2026-12-30", "points": 8})
    assert t.status_code == 200, t.text
    detail = client.get(f"/api/admin/classes/{cid}", headers=ht).json()
    assert any(x["title"] == "班级任务：提交第 1 周作业" for x in detail["tasks"])


def test_course_detail_for_reuse(client, ht):
    d = client.get("/api/admin/courses/1", headers=ht).json()
    assert d["title"] and isinstance(d["chapters"], list)
    assert d["chapters"] and "lessons" in d["chapters"][0]


def test_student_cannot_manage_classes(client, h1):
    assert client.get("/api/admin/classes", headers=h1).status_code == 403
