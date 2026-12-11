def test_lesson_opens_without_join(client, h2):
    d = client.get("/api/courses", headers=h2).json()["items"]
    target = next(x for x in d if not x["enrolled"])
    detail = client.get(f"/api/courses/{target['id']}", headers=h2).json()
    first = detail["chapters"][0]["lessons"][0]
    r = client.get(f"/api/lessons/{first['id']}", headers=h2)
    assert r.status_code == 200, r.text
    assert r.json()["lesson"]["title"]
    after = client.get("/api/courses", headers=h2).json()["items"]
    assert next(x for x in after if x["id"] == target["id"])["enrolled"] is True
