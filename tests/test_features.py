"""新增能力：起点配置、学科对比、测验、证书证据、周任务、组合路径。"""
from __future__ import annotations

import json


def test_profile_options(client, h1):
    d = client.get("/api/profile/options", headers=h1).json()
    assert len(d["levels"]) == 3
    assert {x["code"] for x in d["disciplines"]} == {"软件", "AI", "硬件", "系统云"}


def test_update_profile(client, h2):
    r = client.patch("/api/profile", headers=h2, json={
        "level": "experienced", "primary_discipline": "硬件", "secondary": ["系统云", "软件"]})
    assert r.status_code == 200
    assert r.json()["primary"] == "硬件"
    assert "硬件" not in r.json()["secondary"], "辅学科不能包含主学科"
    me = client.get("/api/auth/me", headers=h2).json()
    assert me["level"] == "experienced" and me["primary_discipline"] == "硬件"


def test_compare(client, h1):
    d = client.get("/api/compare", headers=h1).json()
    assert d["items"] and len(d["items"]) == 26
    assert d["disciplines"] and d["cohort_size"] >= 1
    one = d["items"][0]
    assert {"mine", "cohort", "diff"} <= set(one)


def test_compare_with_job(client, h1):
    d = client.get("/api/compare?job_id=1", headers=h1).json()
    assert d["job"]["title"] == "鲲鹏迁移工程师"
    assert d["job"]["requirements"]


def test_profile_export(client, h1):
    d = client.get("/api/profile/export", headers=h1).json()
    assert d["user"]["name"] == "张明"
    assert len(d["competencies"]) == 26
    assert d["disciplines"]


def test_quiz_list_and_submit(client, h1):
    course = client.get("/api/courses/1", headers=h1).json()
    lessons = [ls for ch in course["chapters"] for ls in ch["lessons"]]
    quiz_lesson = lessons[2]["id"]
    q = client.get(f"/api/lessons/{quiz_lesson}/quiz", headers=h1).json()
    assert q["questions"], "该课时应有测验题"
    answers = {str(item["id"]): [1] for item in q["questions"]}
    r = client.post(f"/api/lessons/{quiz_lesson}/quiz", headers=h1,
                    json={"answers": answers}).json()
    assert r["total"] == len(q["questions"])
    assert r["score"] == r["total"] and r["pct"] == 100
    assert isinstance(r["evidence_created"], list)
    detail = r["details"][0]
    assert detail["correct"] is True and detail["explanation"]


def test_quiz_wrong_answer(client, h2):
    course = client.get("/api/courses/13", headers=h2).json()
    lessons = [ls for ch in course["chapters"] for ls in ch["lessons"]]
    q = client.get(f"/api/lessons/{lessons[2]['id']}/quiz", headers=h2).json()
    answers = {str(item["id"]): [2] for item in q["questions"]}
    r = client.post(f"/api/lessons/{lessons[2]['id']}/quiz", headers=h2,
                    json={"answers": answers}).json()
    assert r["pct"] < 100
    assert any(not x["correct"] for x in r["details"])


def test_submit_certificate(client, h2):
    r = client.post("/api/certificates", headers=h2, json={
        "competency_code": "KP-HW-01", "title": "鲲鹏服务器硬件实操证书",
        "url": "https://www.hikunpeng.com/cn", "kind": "cert", "weight": 20,
        "note": "实验课结业"})
    assert r.status_code == 201
    assert r.json()["status"] == "pending"
    mine = client.get("/api/certificates/mine", headers=h2).json()
    assert mine["items"][0]["status"] == "pending"


def test_certificate_invalid_url(client, h2):
    r = client.post("/api/certificates", headers=h2, json={
        "competency_code": "KP-HW-01", "title": "坏链接", "url": "ftp://x", "kind": "cert"})
    assert r.status_code == 400


def test_admin_review_certificate(client, ht, h2):
    d = client.get("/api/admin/certificates?status_filter=pending", headers=ht).json()
    assert d["items"], "应有待审核证书"
    cid = d["items"][0]["id"]
    before = {i["code"]: i["score"] for i in
              client.get("/api/competencies", headers=h2).json()["items"]}
    r = client.patch(f"/api/admin/certificates/{cid}", headers=ht,
                     json={"action": "approve", "weight": 15, "note": "核对通过"})
    assert r.status_code == 200 and r.json()["status"] == "approved"
    after = {i["code"]: i["score"] for i in
             client.get("/api/competencies", headers=h2).json()["items"]}
    code = d["items"][0]["competency"]["code"]
    assert after[code] >= before[code]
    again = client.patch(f"/api/admin/certificates/{cid}", headers=ht,
                         json={"action": "approve"})
    assert again.status_code == 400, "重复审核应被拒绝"


def test_student_cannot_review_certificate(client, h1):
    assert client.get("/api/admin/certificates", headers=h1).status_code == 403


def test_tasks_and_done(client, h1):
    d = client.get("/api/tasks", headers=h1).json()
    assert d["stats"]["total"] >= 3
    task = d["items"][0]
    r = client.post(f"/api/tasks/{task['id']}/done", headers=h1).json()
    assert r["done"] is True
    after = client.get("/api/tasks", headers=h1).json()
    assert any(t["id"] == task["id"] and t["done"] for t in after["items"])


def test_combo_path(client, h1):
    r = client.post("/api/path", headers=h1, json={
        "target_type": "combo", "primary": "软件", "secondary": ["AI"],
        "weekly_hours": 8, "depth_weight": 70})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["summary"]["mode"] == "combo"
    assert d["summary"]["target_title"].startswith("软件 主修")
    assert d["steps"], "组合路径应给出步骤"
    tasks = client.get("/api/tasks", headers=h1).json()
    assert any("周" in t["title"] for t in tasks["items"])


def test_combo_path_requires_primary(client, h1):
    r = client.post("/api/path", headers=h1, json={
        "target_type": "combo", "secondary": ["AI"], "weekly_hours": 6})
    assert r.status_code == 400


def test_courses_filter_level_and_discipline(client, h1):
    d = client.get("/api/courses?level=入门", headers=h1).json()
    assert d["items"] and all(c["course_level"] == "入门" for c in d["items"])
    hw = client.get("/api/courses?discipline=硬件", headers=h1).json()
    assert hw["items"] and all("硬件" in c["disciplines"] for c in hw["items"])


def test_competency_discipline_filter(client, h1):
    d = client.get("/api/competencies?discipline=硬件", headers=h1).json()
    assert d["items"] and all(i["discipline"] == "硬件" for i in d["items"])
    allc = client.get("/api/competencies", headers=h1).json()
    assert {x["code"] for x in allc["disciplines"]} >= {"软件", "AI", "硬件"}
