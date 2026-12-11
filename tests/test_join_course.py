def test_search_by_course_code(client):
    d = client.get("/api/courses?q=K-C3").json()
    assert d["items"]
    assert any(x["code"] == "K-C3" for x in d["items"])


def test_join_by_course_code(client, h2):
    r = client.post("/api/courses/join", headers=h2, json={"code": "K-C5"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["ok"] is True and d["course_id"] > 0
    again = client.post("/api/courses/join", headers=h2, json={"code": "K-C5"}).json()
    assert again["already"] is True


def test_join_bad_code(client, h2):
    r = client.post("/api/courses/join", headers=h2, json={"code": "NOPE-999"})
    assert r.status_code == 404
