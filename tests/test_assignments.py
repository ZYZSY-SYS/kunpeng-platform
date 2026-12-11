def test_assignment_library_publish(client, ht):
    r = client.post("/api/admin/assignments", headers=ht, json={
        "title": "作业库：部署练习", "description": "完成部署", "due_date": "2027-01-10",
        "points": 12})
    assert r.status_code == 200, r.text
    aid = r.json()["id"]
    items = client.get("/api/admin/assignments", headers=ht).json()["items"]
    assert any(x["id"] == aid for x in items)
    classes = client.get("/api/admin/assignments", headers=ht).json()["classes"]
    cid = classes[0]["id"]
    p = client.post(f"/api/admin/assignments/{aid}/publish", headers=ht,
                    json={"class_id": cid})
    assert p.status_code == 200, p.text
    detail = client.get(f"/api/admin/classes/{cid}", headers=ht).json()
    assert any(t["title"] == "作业库：部署练习" for t in detail["tasks"])


def test_student_cannot_save_assignment(client, h1):
    r = client.post("/api/admin/assignments", headers=h1, json={"title": "x"})
    assert r.status_code == 403
