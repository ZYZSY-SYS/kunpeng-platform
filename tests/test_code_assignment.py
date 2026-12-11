def test_code_assignment_flow(client, ht, h1):
    tasks = client.get("/api/sandbox/tasks").json()["items"]
    sb = next(t for t in tasks if t["lang"] == "python")
    r = client.post("/api/admin/assignments", headers=ht, json={
        "title": "代码作业测试", "description": "写函数", "points": 10,
        "kind": "code", "sandbox_task_id": sb["id"]})
    assert r.status_code == 200, r.text
    aid = r.json()["id"]
    d = client.get("/api/admin/assignments", headers=ht).json()["items"]
    row = next(x for x in d if x["id"] == aid)
    assert row["kind"] == "code" and row["sandbox_task_id"] == sb["id"]

    classes = client.get("/api/admin/assignments", headers=ht).json()["classes"]
    cid = classes[0]["id"]
    client.post(f"/api/admin/assignments/{aid}/publish", headers=ht, json={"class_id": cid})
    tasks_list = client.get(f"/api/admin/classes/{cid}", headers=ht).json()["tasks"]
    tid = next(t["id"] for t in tasks_list if t["title"] == "代码作业测试")

    detail = client.get(f"/api/messages/tasks/{tid}", headers=h1).json()
    assert detail["sandbox"] and detail["task"]["kind"] == "code"
    sub = client.post(f"/api/messages/tasks/{tid}/submit", headers=h1, json={
        "content": "代码提交", "code": "print(1)", "language": sb["lang"]})
    assert sub.status_code == 200, sub.text
    subs = client.get(f"/api/admin/tasks/{tid}/submissions", headers=ht).json()
    assert any(x["code"] == "print(1)" for x in subs["items"])
