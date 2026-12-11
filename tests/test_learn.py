"""学习流程：选课、课时、完成 → 证据。"""
from __future__ import annotations


def _lessons(client, cid, headers):
    d = client.get(f"/api/courses/{cid}", headers=headers).json()
    return [ls["id"] for ch in d["chapters"] for ls in ch["lessons"]]


def test_enroll_and_idempotent(client, h2):
    a = client.post("/api/courses/3/enroll", headers=h2)
    assert a.status_code == 200
    b = client.post("/api/courses/3/enroll", headers=h2)
    assert b.json()["already"] is True


def test_lesson_opens_without_enroll(client, h2):
    r = client.get("/api/lessons/1", headers=h2)
    assert r.status_code == 200, r.text
    assert r.json()["lesson"]["title"]


def test_complete_course_creates_evidence(client):
    """新学员学完一门课 → 进度 100 且生成能力证据。"""
    reg = client.post("/api/auth/register", json={
        "username": "learner_kp", "password": "Learner@2026", "real_name": "试学同学"})
    h = {"Authorization": "Bearer " + reg.json()["access_token"]}
    cid = 1  # K-C1：SYS-01 40 / MIG-01 10
    ids = _lessons(client, cid, h)
    assert len(ids) == 9
    client.post(f"/api/courses/{cid}/enroll", headers=h)
    last = None
    for i in ids:
        last = client.post(f"/api/lessons/{i}/complete", headers=h)
    body = last.json()
    assert body["progress"] == 100 and body["status"] == "finished"
    assert {e["code"] for e in body["evidence_created"]} == {"KP-SYS-01", "KP-MIG-01"}

    comp = client.get("/api/competencies", headers=h).json()
    by = {x["code"]: x["score"] for x in comp["items"]}
    assert by["KP-SYS-01"] >= 40 and by["KP-MIG-01"] >= 10


def test_complete_idempotent_points(client):
    reg = client.post("/api/auth/register", json={
        "username": "learner_kp2", "password": "Learner@2026", "real_name": "试学二号"})
    h = {"Authorization": "Bearer " + reg.json()["access_token"]}
    ids = _lessons(client, 4, h)
    client.post("/api/courses/4/enroll", headers=h)
    first = client.post(f"/api/lessons/{ids[0]}/complete", headers=h).json()
    second = client.post(f"/api/lessons/{ids[0]}/complete", headers=h).json()
    assert first["progress"] == second["progress"]
    assert second["evidence_created"] == []


def test_course_detail_contributions(client, h2):
    d = client.get("/api/courses/6", headers=h2).json()
    codes = {c["code"] for c in d["course"]["contributions"]}
    assert {"KP-MIG-01", "KP-MIG-02", "KP-MIG-03"} <= codes
    assert len(d["chapters"]) == 3


def test_path_needs_login(client):
    assert client.post("/api/path", json={"target_type": "job", "target_id": 1}).status_code == 401
