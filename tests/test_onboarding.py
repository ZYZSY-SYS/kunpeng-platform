def test_onboard_done_marks_user(client, h2):
    r = client.post("/api/profile/onboard-done", headers=h2)
    assert r.status_code == 200, r.text
    me = client.get("/api/auth/me", headers=h2).json()
    assert me["onboard_done"] == 1
