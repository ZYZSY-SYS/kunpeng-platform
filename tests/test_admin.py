"""教学端：权限、映射维护、教师认定证据、学员看板。"""
from __future__ import annotations


def test_student_forbidden(client, h1):
    assert client.get("/api/admin/overview", headers=h1).status_code == 403
    assert client.get("/api/admin/students", headers=h1).status_code == 403


def test_overview(client, ht):
    d = client.get("/api/admin/overview", headers=ht).json()
    kpi = d["kpi"]
    assert {"classes", "students", "courses", "pending", "checkins_today"} <= set(kpi)
    assert kpi["students"] >= 2
    assert kpi["courses"] >= 1
    assert isinstance(d["classes"], list) and isinstance(d["submissions"], list)


def test_admin_courses_mapping(client, ht):
    d = client.get("/api/admin/courses", headers=ht).json()
    assert len(d["items"]) == 16
    assert len(d["competencies"]) == 26
    c1 = next(x for x in d["items"] if x["code"] == "K-C1")
    assert {x["code"] for x in c1["contributions"]} == {"KP-SYS-01", "KP-MIG-01"}


def test_update_mapping(client, ht):
    d = client.get("/api/admin/courses", headers=ht).json()
    comps = {c["code"]: c["id"] for c in d["competencies"]}
    r = client.put("/api/admin/courses/1/competencies", headers=ht, json={"items": [
        {"competency_id": comps["KP-SYS-01"], "weight": 50},
        {"competency_id": comps["KP-MIG-01"], "weight": 10}]})
    assert r.status_code == 200
    detail = client.get("/api/courses/1", headers=ht).json()
    weights = {c["code"]: c["weight"] for c in detail["course"]["contributions"]}
    assert weights["KP-SYS-01"] == 50


def test_update_mapping_invalid(client, ht):
    r = client.put("/api/admin/courses/1/competencies", headers=ht,
                   json={"items": [{"competency_id": 9999, "weight": 20}]})
    assert r.status_code == 400


def test_manual_evidence(client, ht, h2):
    before = {i["code"]: i["score"] for i in
              client.get("/api/competencies", headers=h2).json()["items"]}
    r = client.post("/api/admin/evidence", headers=ht, json={
        "username": "student02", "competency_code": "KP-DB-05", "weight": 20,
        "note": "课程设计认定"})
    assert r.status_code == 201
    after = {i["code"]: i["score"] for i in
             client.get("/api/competencies", headers=h2).json()["items"]}
    assert after["KP-DB-05"] == before["KP-DB-05"] + 20


def test_manual_evidence_unknown_student(client, ht):
    r = client.post("/api/admin/evidence", headers=ht, json={
        "username": "nobody", "competency_code": "KP-DB-05", "weight": 20})
    assert r.status_code == 404


def test_students_board(client, ht):
    d = client.get("/api/admin/students", headers=ht).json()
    s1 = next(x for x in d["items"] if x["username"] == "student01")
    assert s1["avg_score"] > 0
    assert s1["strong"] >= 1
    assert s1["finished"] >= 2


def test_applications_flow(client, ha):
    d = client.get("/api/admin/applications", headers=ha).json()
    assert d["items"]
    app_id = d["items"][0]["id"]
    assert client.patch(f"/api/admin/applications/{app_id}", headers=ha,
                        json={"status": "乱填"}).status_code == 400
    assert client.patch(f"/api/admin/applications/{app_id}", headers=ha,
                        json={"status": "已查看"}).status_code == 200
