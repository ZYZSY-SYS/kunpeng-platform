"""课程审核上架与企业岗位学习需求。"""
from __future__ import annotations


def _submitted_course(client, ht):
    body = {
        "title": "边缘计算项目实战", "subtitle": "审核用", "domain": "系统",
        "kind": "项目", "course_level": "实战", "hours": 12,
        "competencies": [{"code": "KP-HW-04", "weight": 20}],
        "chapters": [{"title": "第一章", "lessons": [
            {"title": "边缘部署", "kind": "video", "duration_min": 20,
             "video_url": "https://example.com/v.mp4",
             "attachment_url": "/uploads/demo.pdf", "attachment_name": "demo.pdf"}]}],
    }
    r = client.post("/api/admin/courses", headers=ht, json=body)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_teacher_submission_is_pending(client, ht):
    cid = _submitted_course(client, ht)
    d = client.get("/api/admin/courses", headers=ht).json()
    item = next(x for x in d["items"] if x["id"] == cid)
    assert item["status"] == "pending"
    assert item["teacher"] == "王建国"


def test_admin_approve_makes_visible(client, ht, h1, ha):
    cid = _submitted_course(client, ht)
    assert client.patch(f"/api/admin/courses/{cid}/status", headers=ha,
                        json={"status": "published"}).status_code == 200
    d = client.get("/api/courses", headers=h1).json()
    assert any(x["id"] == cid for x in d["items"])


def test_course_submission_requires_video_and_ppt(client, ht):
    r = client.post("/api/admin/courses", headers=ht, json={
        "title": "只有文字", "chapters": [{"title": "第一章", "lessons": [
            {"title": "无视频", "kind": "video", "duration_min": 20}]}]})
    assert r.status_code == 400


def test_create_job_and_learning_need(client, ht):
    r = client.post("/api/admin/jobs", headers=ht, json={
        "title": "边缘计算工程师", "company": "云栈科技", "city": "广州",
        "salary_min": 12, "salary_max": 20,
        "requirements": [{"code": "KP-HW-04", "required": 60},
                         {"code": "KP-SYS-03", "required": 50}]})
    assert r.status_code == 201
    d = client.get("/api/admin/jobs", headers=ht).json()
    job = next(x for x in d["items"] if x["title"] == "边缘计算工程师")
    assert len(job["requirements"]) == 2
    assert job["learning"]["hours"] > 0
    assert job["learning"]["courses"]


def test_student_cannot_manage_jobs(client, h1):
    assert client.get("/api/admin/jobs", headers=h1).status_code == 403
