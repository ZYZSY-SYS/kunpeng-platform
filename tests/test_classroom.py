def test_classroom_payload(client, h1):
    d = client.get("/api/courses/1/classroom", headers=h1).json()
    assert d["course"]["title"]
    assert d["announcements"] and d["announcements"][0]["title"]
    assert d["lessons"]
    today = d["checkin"]
    assert "done" in today and "count_today" in today


def test_checkin_once_per_day(client, h1):
    first = client.post("/api/courses/2/checkin", headers=h1).json()
    assert first["done"] is True
    second = client.post("/api/courses/2/checkin", headers=h1).json()
    assert second["already"] is True
    d = client.get("/api/courses/2/classroom", headers=h1).json()
    assert d["checkin"]["done"] is True
