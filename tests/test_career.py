"""求职推荐：按能力推荐岗位并提炼待补知识点。"""
from __future__ import annotations


def test_career_recommend(client, h1):
    d = client.get("/api/career/recommend", headers=h1).json()
    assert d["items"], "应有推荐岗位"
    top = d["items"][0]
    assert 0 <= top["match"] <= 100
    assert {"title", "company", "gaps", "courses", "hours"} <= set(top)
    assert d["summary"], "应生成提炼话术"
    assert d["strengths_direction"]


def test_career_requires_login(client):
    assert client.get("/api/career/recommend").status_code == 401
