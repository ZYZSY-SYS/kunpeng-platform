def test_teacher_course_publish_reaches_student(client, ht, ha, h1):
    r = client.post("/api/admin/courses", headers=ht, json={
        "title": "打通测试课程", "domain": "系统", "kind": "理论", "hours": 2,
        "chapters": [{"title": "第一章", "lessons": [
            {"title": "打通课时", "kind": "doc", "duration_min": 10, "content": "测试内容"}]}]})
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    before = client.get("/api/courses", headers=h1).json()["items"]
    assert not any(x["id"] == cid for x in before)
    assert client.patch(f"/api/admin/courses/{cid}/status", headers=ha,
                        json={"status": "published"}).status_code == 200
    after = client.get("/api/courses", headers=h1).json()["items"]
    assert any(x["id"] == cid for x in after)
    detail = client.get(f"/api/courses/{cid}", headers=h1).json()
    lesson = detail["chapters"][0]["lessons"][0]
    assert client.get(f"/api/lessons/{lesson['id']}", headers=h1).status_code == 200


def test_assignment_publish_reaches_student_and_back(client, ht, h1):
    classes = client.get("/api/admin/classes", headers=ht).json()["items"]
    cid = next(x["id"] for x in classes
               if x["kind"] == "social" and (x["name"].startswith("鲲鹏迁移") or x["members"] > 0))
    r = client.post("/api/admin/assignments", headers=ht, json={
        "title": "打通测试作业", "description": "提交说明和附件", "points": 5})
    aid = r.json()["id"]
    client.post(f"/api/admin/assignments/{aid}/publish", headers=ht, json={"class_id": cid})
    rem = client.get("/api/messages/reminders", headers=h1).json()["teacher_tasks"]
    task = next(x for x in rem if x["title"] == "打通测试作业")
    sub = client.post(f"/api/messages/tasks/{task['id']}/submit", headers=h1, json={
        "content": "已完成", "attachment_url": "/uploads/demo.pdf",
        "attachment_name": "demo.pdf"})
    assert sub.status_code == 200
    subs = client.get(f"/api/admin/tasks/{task['id']}/submissions", headers=ht).json()["items"]
    row = next(x for x in subs if x["content"] == "已完成")
    assert row["attachment_url"] == "/uploads/demo.pdf"


def test_uploaded_file_is_downloadable(client, ht):
    r = client.post("/api/uploads", headers=ht,
                    files={"file": ("dl.pdf", b"%PDF-1.4 demo", "application/pdf")})
    assert r.status_code == 200
    url = r.json()["url"]
    got = client.get(url)
    assert got.status_code == 200
    assert got.content.startswith(b"%PDF")
