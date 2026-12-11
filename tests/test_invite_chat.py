def test_invite_sent_to_chat(client, hr_token, h2):
    hr_me = client.get("/api/auth/me", headers=hr_token).json()
    apps = client.get("/api/admin/applications", headers=hr_token).json()["items"]
    cand = next((a for a in apps if a.get("user_id")), None)
    assert cand is not None
    r = client.post("/api/admin/interview-invites", headers=hr_token, json={
        "direction": "network", "days": 3, "title": "聊天邀请测试",
        "candidate_id": cand["user_id"]})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body.get("sent_to")

    hist = client.get(f"/api/messages/{hr_me['id']}", headers=h2).json()
    msgs = hist.get("messages", [])
    found = [m for m in msgs if (m.get("attachment_url") or "").find(body["token"]) >= 0]
    assert found, "候选人聊天里没有收到面试链接"
    assert "邀请你参加" in found[-1]["content"]
