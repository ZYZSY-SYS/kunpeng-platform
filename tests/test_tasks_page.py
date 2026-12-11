def test_admin_tasks_include_class_and_submissions(client, ht):
    d = client.get("/api/admin/tasks", headers=ht).json()
    assert d["items"]
    row = d["items"][0]
    assert "class" in row and "submissions" in row


def test_task_submissions_endpoint(client, ht, h1):
    d = client.get("/api/admin/tasks", headers=ht).json()
    tid = d["items"][0]["id"]
    client.post(f"/api/messages/tasks/{tid}/submit", headers=h1,
                json={"content": "任务页提交测试"})
    subs = client.get(f"/api/admin/tasks/{tid}/submissions", headers=ht).json()
    assert any(x["content"] == "任务页提交测试" for x in subs["items"])
