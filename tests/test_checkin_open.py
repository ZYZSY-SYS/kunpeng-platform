def test_teacher_initiated_checkin(client, ht, h1):
    d = client.get("/api/admin/classes", headers=ht).json()["items"]
    c = next(x for x in d if x["kind"] == "social")
    client.patch(f"/api/admin/classes/{c['id']}", headers=ht, json={"course_id": 1})
    r = client.post(f"/api/admin/classes/{c['id']}/checkin-open", headers=ht)
    assert r.status_code == 200, r.text
    classroom = client.get("/api/courses/1/classroom", headers=h1).json()
    assert any("签到" in a["title"] for a in classroom["announcements"])
