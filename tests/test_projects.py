"""项目实战：项目库、报名、交付、审核、项目证据。"""
from __future__ import annotations


def test_project_list_public(client):
    d = client.get("/api/projects").json()
    assert d["total"] >= 2
    assert all(x["comp_count"] >= 1 for x in d["items"])


def test_project_detail(client, h1):
    d = client.get("/api/projects/1", headers=h1).json()
    assert d["title"] == "鲲鹏迁移交付实战"
    assert len(d["tasks"]) == 3
    assert {c["code"] for c in d["competencies"]} == {"KP-MIG-01", "KP-MIG-02", "KP-PERF-03", "KP-SYS-01"}
    assert d["my"] is None


def test_enroll_idempotent(client, h1):
    a = client.post("/api/projects/1/enroll", headers=h1).json()
    b = client.post("/api/projects/1/enroll", headers=h1).json()
    assert a["enrollment_id"] == b["enrollment_id"]
    d = client.get("/api/projects/1", headers=h1).json()
    assert d["my"]["status"] == "joined"


def test_submit_requires_enroll(client, h2):
    r = client.post("/api/projects/1/submit", headers=h2,
                    json={"task_id": 1, "content": "没报名直接提交"})
    assert r.status_code == 400


def test_submit_and_approve_generates_evidence(client, h1, ht):
    client.post("/api/projects/1/enroll", headers=h1)
    d = client.get("/api/projects/1", headers=h1).json()
    tasks = [t["id"] for t in d["tasks"]]
    for tid in tasks:
        r = client.post("/api/projects/1/submit", headers=h1,
                        json={"task_id": tid, "content": "交付说明", "url": "https://example.com/x"})
        assert r.status_code == 200
    subs = client.get("/api/projects/admin/submissions?status_filter=pending", headers=ht).json()
    assert len([s for s in subs["items"] if "鲲鹏迁移" in s["project"]]) == 3
    before_points = client.get("/api/auth/me", headers=h1).json()["points"]
    before = {i["code"]: i["score"] for i in
              client.get("/api/competencies", headers=h1).json()["items"]}
    for s in [x for x in subs["items"] if "鲲鹏迁移" in x["project"]]:
        client.patch(f"/api/projects/admin/submissions/{s['id']}", headers=ht,
                     json={"action": "approve", "feedback": "通过", "score": 10})
    after = {i["code"]: i["score"] for i in
             client.get("/api/competencies", headers=h1).json()["items"]}
    assert after["KP-MIG-01"] == min(100, before["KP-MIG-01"] + 30)
    assert client.get("/api/auth/me", headers=h1).json()["points"] == before_points + 50
    d = client.get("/api/projects/1", headers=h1).json()
    assert d["my"]["status"] == "approved"


def test_student_cannot_review(client, h1):
    assert client.get("/api/projects/admin/submissions", headers=h1).status_code == 403


def test_invalid_task(client, h1):
    client.post("/api/projects/2/enroll", headers=h1)
    r = client.post("/api/projects/2/submit", headers=h1,
                    json={"task_id": 99999, "content": "无效任务"})
    assert r.status_code == 404


def test_project_404(client, h1):
    assert client.get("/api/projects/99999", headers=h1).status_code == 404
