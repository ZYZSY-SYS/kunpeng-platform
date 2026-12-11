def test_message_attachment(client, h1, ht):
    peers = client.get("/api/messages/contacts", headers=h1).json()["items"]
    teacher = next(x for x in peers if x["name"] == "王建国")
    r = client.post(f"/api/messages/{teacher['id']}", headers=h1, json={
        "content": "实验截图", "attachment_url": "/uploads/demo.png",
        "attachment_name": "demo.png", "attachment_kind": "image"})
    assert r.status_code == 200, r.text
    t_peers = client.get("/api/messages/contacts", headers=ht).json()["items"]
    student = next(x for x in t_peers if x["name"] == "张明")
    hist = client.get(f"/api/messages/{student['id']}", headers=ht).json()
    assert any(m["attachment_url"] == "/uploads/demo.png" for m in hist["messages"])


def test_task_submission_flow(client, ht, h1):
    classes = client.get("/api/admin/classes", headers=ht).json()["items"]
    cid = classes[0]["id"]
    t = client.post(f"/api/admin/classes/{cid}/tasks", headers=ht, json={
        "title": "附件测试任务", "due_date": "2026-12-31", "points": 5})
    assert t.status_code == 200, t.text
    tid = t.json()["id"]
    r = client.post(f"/api/messages/tasks/{tid}/submit", headers=h1, json={
        "content": "已完成", "attachment_url": "/uploads/demo.png",
        "attachment_name": "demo.png"})
    assert r.status_code == 200, r.text
    mine = client.get("/api/messages/tasks/submissions/mine", headers=h1).json()["items"]
    assert any(x["task_id"] == tid for x in mine)
    subs = client.get(f"/api/admin/classes/{cid}/submissions", headers=ht).json()["items"]
    assert any(x["task_id"] == tid and x["student"] for x in subs)


def test_upload_allows_student(client, h1):
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    r = client.post("/api/uploads", headers=h1,
                    files={"file": ("x.png", png, "image/png")})
    assert r.status_code == 200, r.text
    assert r.json()["url"].startswith("/uploads/")
