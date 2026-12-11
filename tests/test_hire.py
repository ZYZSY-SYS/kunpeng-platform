"""招聘端：岗位路线、候选人、企业发证与学习任务。"""
from __future__ import annotations


def _hr(client):
    r = client.post("/api/auth/login", json={"username": "hr01", "password": "Hr@2026"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def test_hire_overview(client):
    h = _hr(client)
    d = client.get("/api/hire/overview", headers=h).json()
    assert d["jobs"]
    job = d["jobs"][0]
    assert job["requirements"] and job["courses"]
    assert job["hours"] > 0


def test_candidates_ranked(client):
    h = _hr(client)
    job = client.get("/api/hire/overview", headers=h).json()["jobs"][0]
    d = client.get(f"/api/hire/candidates?job_id={job['job_id']}", headers=h).json()
    assert d["items"]
    matches = [x["match"] for x in d["items"]]
    assert matches == sorted(matches, reverse=True)


def test_enterprise_certificate(client):
    h = _hr(client)
    job = client.post("/api/admin/jobs", headers=h, json={
        "title": "系统运维实习生", "company": "测试企业",
        "requirements": [{"code": "KP-SYS-01", "required": 40}]}).json()
    cands = client.get(f"/api/hire/candidates?job_id={job['id']}", headers=h).json()["items"]
    best = cands[0]
    r = client.post("/api/hire/certificates", headers=h, json={
        "job_id": job["id"], "user_id": best["user_id"]})
    assert r.status_code == 201, r.text
    assert r.json()["issuer"] == "enterprise"
    certs = client.get("/api/hire/certificates", headers=h).json()
    assert any(x["issuer_name"] == "测试企业" for x in certs["items"])


def test_student_cannot_use_hire(client, h1):
    assert client.get("/api/hire/overview", headers=h1).status_code == 403
