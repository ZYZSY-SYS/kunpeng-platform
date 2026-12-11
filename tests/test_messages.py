def test_contacts_and_unread(client, h1):
    d = client.get("/api/messages/contacts", headers=h1).json()
    roles = {x["role"] for x in d["items"]}
    assert {"teacher", "hr"} <= roles
    assert d["unread"] >= 1


def test_send_and_receive(client, h1, ht):
    peers = client.get("/api/messages/contacts", headers=h1).json()["items"]
    teacher = next(x for x in peers if x["name"] == "王建国")
    r = client.post(f"/api/messages/{teacher['id']}", headers=h1,
                    json={"content": "老师好，实验已完成"})
    assert r.status_code == 200, r.text
    t_peers = client.get("/api/messages/contacts", headers=ht).json()["items"]
    student = next(x for x in t_peers if x["name"] == "张明")
    resp = client.get(f"/api/messages/{student['id']}", headers=ht)
    assert resp.status_code == 200, resp.text
    hist = resp.json()
    assert any(m["content"] == "老师好，实验已完成" for m in hist["messages"])
    after = client.get("/api/messages/contacts", headers=ht).json()
    assert after["unread"] == 0


def test_reminders(client, h1):
    d = client.get("/api/messages/reminders", headers=h1).json()
    assert "tasks" in d and "courses" in d and "count" in d


def test_message_guards(client, h1, h2):
    peers = client.get("/api/messages/contacts", headers=h1).json()["items"]
    teacher = next(x for x in peers if x["name"] == "王建国")
    r = client.post(f"/api/messages/{teacher['id']}", headers=h1, json={"content": ""})
    assert r.status_code == 400
    d = client.get("/api/messages/contacts", headers=h2).json()
    assert d["items"]
