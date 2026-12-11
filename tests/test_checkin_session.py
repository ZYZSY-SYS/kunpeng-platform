def test_qrcode_checkin_session(client, ht, h2):
    d = client.get("/api/admin/classes", headers=ht).json()["items"]
    c = next(x for x in d if x["kind"] == "campus")
    client.patch(f"/api/admin/classes/{c['id']}", headers=ht, json={"course_id": 1})
    s = client.post(f"/api/admin/classes/{c['id']}/checkin-sessions", headers=ht,
                    json={"mode": "qrcode", "duration_min": 15})
    assert s.status_code == 200, s.text
    code = s.json()["code"]
    assert code
    detail = client.get(f"/api/admin/classes/{c['id']}/checkin", headers=ht).json()
    assert detail["sessions"] and detail["sessions"][0]["mode"] == "qrcode"
    bad = client.post("/api/courses/1/checkin?code=XXXX", headers=h2)
    assert bad.status_code == 400
    good = client.post(f"/api/courses/1/checkin?code={code}", headers=h2)
    assert good.status_code == 200, good.text
    after = client.get(f"/api/admin/classes/{c['id']}/checkin", headers=ht).json()
    assert any(x["name"] == "李雨桐" for x in after["signed"])
