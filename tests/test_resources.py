"""学习资源：挂能力项、筛选、教师维护。"""
from __future__ import annotations


def test_list_resources(client, h1):
    d = client.get("/api/resources", headers=h1).json()
    assert d["total"] == 45
    assert d["kinds"] and d["providers"]
    providers = {p["name"] for p in d["providers"]}
    assert {"MDN", "W3School", "GitHub", "华为人才在线"} <= providers


def test_filter_by_kind(client, h1):
    d = client.get("/api/resources?kind=syntax", headers=h1).json()
    assert d["total"] >= 2
    assert all(i["kind"] == "syntax" for i in d["items"])


def test_filter_by_competency(client, h1):
    d = client.get("/api/resources?competency=KP-DB-01", headers=h1).json()
    assert d["total"] == 3
    assert all(i["competency"]["code"] == "KP-DB-01" for i in d["items"])


def test_unknown_competency_returns_empty(client, h1):
    d = client.get("/api/resources?competency=KP-NONE", headers=h1).json()
    assert d["total"] == 0 and d["items"] == []


def test_competency_detail_has_resources(client, h1):
    d = client.get("/api/competencies/KP-DB-01", headers=h1).json()
    assert len(d["resources"]) == 3
    assert any(r["provider"] == "W3School" for r in d["resources"])


def test_lesson_has_extended_reading(client, h2):
    course = client.get("/api/courses/4", headers=h2).json()
    lesson_id = course["chapters"][0]["lessons"][0]["id"]
    d = client.get(f"/api/lessons/{lesson_id}", headers=h2).json()
    assert d["resources"], "课时页应有延伸阅读"


def test_resources_public(client):
    """学习资源对未登录开放浏览。"""
    d = client.get("/api/resources")
    assert d.status_code == 200
    assert d.json()["total"] == 45


def test_admin_resource_crud(client, ht):
    r = client.post("/api/admin/resources", headers=ht, json={
        "competency_code": "KP-DB-01", "title": "SQL 进阶练习",
        "url": "https://www.w3school.com.cn/sql/index.asp",
        "kind": "syntax", "provider": "W3School", "note": "测试新增"})
    assert r.status_code == 201
    rid = r.json()["id"]
    assert client.get("/api/resources?competency=KP-DB-01", headers=ht).json()["total"] == 4
    assert client.delete(f"/api/admin/resources/{rid}", headers=ht).status_code == 200
    assert client.get("/api/resources?competency=KP-DB-01", headers=ht).json()["total"] == 3


def test_student_cannot_manage_resources(client, h1):
    assert client.get("/api/admin/resources", headers=h1).status_code == 403
    assert client.post("/api/admin/resources", headers=h1, json={
        "competency_code": "KP-DB-01", "title": "x", "url": "https://example.com"}).status_code == 403
