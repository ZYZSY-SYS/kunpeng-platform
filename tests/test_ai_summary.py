"""AI 课程/课时概括。"""
from __future__ import annotations


def test_lesson_ai_summary(client, h1):
    course = client.get("/api/courses/1", headers=h1).json()
    ls = course["chapters"][0]["lessons"][0]
    d = client.get(f"/api/ai/lesson/{ls['id']}", headers=h1).json()
    assert d["summary"] and len(d["points"]) >= 1
    assert d["title"] == ls["title"]
    assert "一句话概括" in d["summary"]


def test_course_ai_summary(client, h1):
    d = client.get("/api/ai/course/1", headers=h1).json()
    assert d["title"] and d["outline"]
    assert d["intro"] and "学时" in d["intro"]
    assert d["advice"]


def test_ai_requires_login(client):
    assert client.get("/api/ai/course/1").status_code == 401
