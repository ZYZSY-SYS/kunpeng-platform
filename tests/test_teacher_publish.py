def test_teacher_publish_task(client, ht, h1):
    r = client.post("/api/admin/tasks", headers=ht, json={
        "title": "教师发布：完成一次迁移演练",
        "description": "测试用", "due_date": "2026-12-28", "points": 12})
    assert r.status_code == 200, r.text
    assert r.json()["title"] == "教师发布：完成一次迁移演练"
    items = client.get("/api/admin/tasks", headers=ht).json()["items"]
    assert any(x["title"] == "教师发布：完成一次迁移演练" for x in items)
    rem = client.get("/api/messages/reminders", headers=h1).json()
    assert any(t["title"] == "教师发布：完成一次迁移演练" for t in rem["teacher_tasks"])


def test_teacher_publish_video(client, ht):
    r = client.post("/api/admin/videos", headers=ht, json={
        "title": "教师视频：迁移演示", "description": "测试", "url": "https://example.com/demo.mp4"})
    assert r.status_code == 200, r.text
    items = client.get("/api/admin/videos", headers=ht).json()["items"]
    assert any(v["title"] == "教师视频：迁移演示" for v in items)


def test_student_cannot_publish(client, h1):
    r = client.post("/api/admin/tasks", headers=h1, json={"title": "x"})
    assert r.status_code == 403
