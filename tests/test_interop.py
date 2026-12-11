def _class_id(client, ht, kind):
    items = client.get("/api/admin/classes", headers=ht).json()["items"]
    seeded = [x for x in items if x["kind"] == kind and x["name"].startswith("鲲鹏迁移")]
    return (seeded or [x for x in items if x["kind"] == kind and x["members"] > 0])[0]["id"]


def test_class_task_only_visible_to_members(client, ht, h1, h2):
    cid = _class_id(client, ht, "social")  # student01 在社会班
    t = client.post(f"/api/admin/classes/{cid}/tasks", headers=ht, json={
        "title": "仅本班可见任务", "due_date": "2026-12-30", "points": 5})
    assert t.status_code == 200
    a = client.get("/api/messages/reminders", headers=h1).json()["teacher_tasks"]
    b = client.get("/api/messages/reminders", headers=h2).json()["teacher_tasks"]
    assert any(x["title"] == "仅本班可见任务" for x in a)
    assert not any(x["title"] == "仅本班可见任务" for x in b)


def test_teacher_notice_visible_to_student(client, ht, h1):
    cid = _class_id(client, ht, "social")
    client.patch(f"/api/admin/classes/{cid}", headers=ht, json={"course_id": 1})
    r = client.post("/api/admin/courses/1/announcements", headers=ht, json={
        "title": "互通测试通知", "content": "学生应该能看到这条通知"})
    assert r.status_code == 200, r.text
    d = client.get("/api/courses/1/classroom", headers=h1).json()
    assert any(a["title"] == "互通测试通知" for a in d["announcements"])


def test_checkin_visible_on_teacher_class(client, ht, h1):
    cid = _class_id(client, ht, "social")
    client.patch(f"/api/admin/classes/{cid}", headers=ht, json={"course_id": 1})
    client.post(f"/api/admin/classes/{cid}/checkin-sessions", headers=ht,
                json={"mode": "click", "duration_min": 30})
    client.post("/api/courses/1/checkin", headers=h1)
    detail = client.get(f"/api/admin/classes/{cid}", headers=ht).json()
    assert detail["checkin"]["count"] >= 1
    assert any(x["name"] == "张明" for x in detail["checkin"]["checked"])


def test_student_sees_teacher_video(client, h1):
    v = client.get("/api/videos", headers=h1).json()["items"]
    assert v and v[0]["title"]


def test_course_status_admin_only(client, ht):
    r = client.patch("/api/admin/courses/1/status", headers=ht, json={"status": "published"})
    assert r.status_code == 403
