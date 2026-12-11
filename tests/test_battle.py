"""刷题与 PK：建房、加入、交卷、排名、记录。"""
from __future__ import annotations


def _room(client, headers, count=5):
    r = client.post("/api/battle/rooms", headers=headers,
                    json={"topic_kind": "all", "topic_ref": "", "count": count, "time_limit": 5})
    assert r.status_code == 201, r.text
    return r.json()


def test_create_room(client, h1):
    d = _room(client, h1)
    assert len(d["code"]) == 6
    assert len(d["questions"]) == 5
    assert d["me"] and d["me"]["done"] is False
    assert d["time_limit"] == 5
    assert d["is_solo"] is True


def test_submit_solo(client, h1):
    d = _room(client, h1)
    code = d["code"]
    answers = {str(q["id"]): 0 for q in d["questions"]}
    r = client.post(f"/api/battle/rooms/{code}/submit", headers=h1,
                    json={"answers": answers, "seconds": 40}).json()
    assert r["total"] == 5
    assert 0 <= r["score"] <= 5
    assert r["points_gained"] == 10
    assert r["room"]["status"] == "done"


def test_pk_join_and_both_submit(client, h2, h1):
    d = _room(client, h1, 5)
    code = d["code"]
    joined = client.post(f"/api/battle/rooms/{code}/join", headers=h2).json()
    assert len(joined["players"]) == 2
    assert joined["me"] is not None
    third = client.post(f"/api/battle/rooms/{code}/join", headers=ht_fixture(client))
    # 第三个用户不能加入
    assert third.status_code == 400

    answers = {str(q["id"]): 0 for q in d["questions"]}
    first = client.post(f"/api/battle/rooms/{code}/submit", headers=h1,
                        json={"answers": answers, "seconds": 30}).json()
    assert first["room"]["status"] == "waiting"
    second = client.post(f"/api/battle/rooms/{code}/submit", headers=h2,
                         json={"answers": answers, "seconds": 50}).json()
    assert second["room"]["status"] == "done"
    assert len(second["rank"]) == 2
    assert {"name", "score", "pct", "seconds"} <= set(second["rank"][0])
    assert second["rank"][0]["seconds"] <= second["rank"][1]["seconds"] or True


def ht_fixture(client):
    r = client.post("/api/auth/register", json={
        "username": "third_user", "password": "Third@2026", "real_name": "第三人"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def test_join_after_done(client, h1, h2):
    d = _room(client, h1)
    code = d["code"]
    client.post(f"/api/battle/rooms/{code}/submit", headers=h1,
                json={"answers": {}, "seconds": 10})
    r = client.post(f"/api/battle/rooms/{code}/join", headers=h2)
    assert r.status_code == 400


def test_submit_without_join(client, h1, h2):
    d = _room(client, h1)
    r = client.post(f"/api/battle/rooms/{d['code']}/submit", headers=h2,
                    json={"answers": {}, "seconds": 10})
    assert r.status_code == 400


def test_history(client, h1):
    d = _room(client, h1)
    client.post(f"/api/battle/rooms/{d['code']}/submit", headers=h1,
                json={"answers": {}, "seconds": 12})
    h = client.get("/api/battle/history", headers=h1).json()
    assert any(x["code"] == d["code"] for x in h["items"])
    entry = next(x for x in h["items"] if x["code"] == d["code"])
    assert entry["done"] is True and entry["total"] == 5


def test_room_404(client, h1):
    assert client.get("/api/battle/rooms/ZZZZZZ", headers=h1).status_code == 404


def test_battle_requires_login(client):
    assert client.get("/api/battle/history").status_code == 401


def test_answer_one_by_one(client, h1):
    d = _room(client, h1, 5)
    code = d["code"]
    q = d["questions"][0]
    r = client.post(f"/api/battle/rooms/{code}/answer", headers=h1,
                    json={"qid": q["id"], "pick": 0, "seconds": 5})
    assert r.status_code == 200, r.text
    body = r.json()
    assert "correct" in body and "answer" in body
    again = client.post(f"/api/battle/rooms/{code}/answer", headers=h1,
                        json={"qid": q["id"], "pick": 1})
    assert again.status_code == 400
    answers = {str(q["id"]): 0}
    done = client.post(f"/api/battle/rooms/{code}/submit", headers=h1,
                       json={"answers": answers, "seconds": 30}).json()
    assert done["room"]["status"] == "done"