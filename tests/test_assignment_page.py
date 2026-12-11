def test_task_detail_and_submission(client, h1):
    rem = client.get("/api/messages/reminders", headers=h1).json()
    assert rem["teacher_tasks"], "需要老师任务做演示数据"
    tid = rem["teacher_tasks"][0]["id"]
    d = client.get(f"/api/messages/tasks/{tid}", headers=h1).json()
    assert d["task"]["title"]
    r = client.post(f"/api/messages/tasks/{tid}/submit", headers=h1,
                    json={"content": "页面提交测试", "attachment_url": "", "attachment_name": ""})
    assert r.status_code == 200, r.text
    again = client.get(f"/api/messages/tasks/{tid}", headers=h1).json()
    assert again["submission"] is not None
    assert again["submission"]["content"] == "页面提交测试"
