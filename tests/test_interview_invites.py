def test_interview_invite_flow(client, hr_token, h1):
    r = client.post("/api/admin/interview-invites", headers=hr_token, json={
        "direction": "network", "days": 3, "title": "测试邀请"})
    assert r.status_code == 201, r.text
    inv = r.json()
    token = inv["token"]
    assert token in inv["link"] and "direction=" in inv["link"]

    info = client.get(f"/api/interview/invite/{token}", headers=h1)
    assert info.status_code == 200
    assert info.json()["status"] == "open"

    started = client.post(f"/api/interview/invite/{token}/start", headers=h1)
    assert started.status_code == 201, started.text
    assert started.json()["question"]["total"] >= 10

    rows = client.get("/api/admin/interview-invites", headers=hr_token).json()["items"]
    row = next(x for x in rows if x["token"] == token)
    assert row["status"] == "used"
    assert row["candidate"]

    again = client.post(f"/api/interview/invite/{token}/start", headers=h1)
    assert again.status_code == 400
