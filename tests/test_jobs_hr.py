def test_jobs_have_hr_contact(client, h1):
    items = client.get("/api/jobs", headers=h1).json()["items"]
    assert items
    assert all(x.get("hr_id", 0) > 0 for x in items[:5])
    jid = items[0]["id"]
    detail = client.get(f"/api/jobs/{jid}", headers=h1).json()
    assert detail.get("hr_id", 0) > 0
