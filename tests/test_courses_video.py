"""课程视频/课件上传、教师投稿课程。"""
from __future__ import annotations

import io


def _png_bytes() -> bytes:
    # 1x1 透明 PNG
    return bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
        "890000000a49444154789c6360000002000154a24f5f0000000049454e44ae426082")


def test_upload_allows_student_docs(client, h1):
    r = client.post("/api/uploads", headers=h1,
                    files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 200


def test_upload_rejects_bad_ext(client, ht):
    r = client.post("/api/uploads", headers=ht,
                    files={"file": ("a.exe", b"MZ", "application/octet-stream")})
    assert r.status_code == 400


def test_upload_pdf(client, ht):
    r = client.post("/api/uploads", headers=ht,
                    files={"file": ("课件.pdf", b"%PDF-1.4 demo", "application/pdf")})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["url"].startswith("/uploads/") and d["kind"] == "doc"
    # 上传后的静态文件可访问
    assert client.get(d["url"]).status_code == 200


def test_create_course_with_video_and_ppt(client, ht, h1):
    up = client.post("/api/uploads", headers=ht,
                     files={"file": ("demo.pdf", b"%PDF-1.4 course", "application/pdf")})
    att = up.json()
    r = client.post("/api/admin/courses", headers=ht, json={
        "title": "Kubernetes 入门实战", "subtitle": "从容器到滚动发布",
        "domain": "系统", "kind": "理论+实验", "course_level": "进阶", "hours": 16,
        "summary": "老师自建视频课", "competencies": [{"code": "KP-CLOUD-02", "weight": 30}],
        "chapters": [{"title": "第一章", "lessons": [
            {"title": "容器与 Pod", "kind": "video", "duration_min": 18,
             "video_url": "https://media.example.com/k8s.mp4",
             "attachment_url": att["url"], "attachment_name": att["name"]},
            {"title": "滚动发布实验", "kind": "lab", "duration_min": 30,
             "video_url": "", "content": "按步骤完成滚动发布并记录结果"},
        ]}],
    })
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    client.post(f"/api/courses/{cid}/enroll", headers=h1)
    d = client.get(f"/api/courses/{cid}", headers=h1).json()
    assert d["course"]["title"] == "Kubernetes 入门实战"
    lesson = d["chapters"][0]["lessons"][0]
    assert lesson["video_url"].endswith(".mp4")
    assert lesson["attachment_url"] == att["url"]
    assert lesson["attachment_name"] == att["name"]


def test_course_create_requires_teacher(client, h1):
    r = client.post("/api/admin/courses", headers=h1, json={"title": "学生不能发课"})
    assert r.status_code == 403


def test_my_applications(client, h1):
    d = client.get("/api/jobs/my/applications", headers=h1).json()
    assert isinstance(d["items"], list)


def test_doc_only_course_ok(client, ht, ha):
    r = client.post("/api/admin/courses", headers=ht, json={
        "title": "openGauss 文档课", "domain": "数据库", "kind": "文档",
        "chapters": [{"title": "第一章", "lessons": [
            {"title": "安装手册", "kind": "doc", "duration_min": 15,
             "attachment_url": "/uploads/doc.pdf", "attachment_name": "doc.pdf"}]}],
    })
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    client.patch(f"/api/admin/courses/{cid}/status", headers=ha, json={"status": "published"})
    d = client.get("/api/courses", headers=ht).json()
    assert any(x["id"] == cid for x in d["items"])


def test_lesson_needs_material(client, ht):
    r = client.post("/api/admin/courses", headers=ht, json={
        "title": "空课时", "chapters": [{"title": "第一章", "lessons": [
            {"title": "什么都没有", "kind": "video"}]}]})
    assert r.status_code == 400