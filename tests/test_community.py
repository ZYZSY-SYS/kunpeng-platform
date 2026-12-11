"""知识圈：自建话题、加入、发帖、评论。"""
from __future__ import annotations


def test_topics_seeded(client, h1):
    d = client.get("/api/community/topics", headers=h1).json()
    assert d["total"] >= 3
    titles = {t["title"] for t in d["items"]}
    assert "鲲鹏迁移实战答疑" in titles


def test_create_topic(client, h1):
    r = client.post("/api/community/topics", headers=h1, json={
        "title": "我的考研与就业平衡", "description": "聊聊怎么兼顾", "emoji": "🎯",
        "competency_code": "KP-SW-01", "tags": "规划,就业"})
    assert r.status_code == 201
    tid = r.json()["id"]
    d = client.get(f"/api/community/topics/{tid}", headers=h1).json()
    assert d["topic"]["owner"] == "张明"
    assert d["topic"]["joined"] is True, "圈主自动加入"
    assert d["topic"]["competency"]["code"] == "KP-SW-01"


def test_join_requires_login(client):
    assert client.get("/api/community/topics").status_code == 401


def test_join_toggle(client, h2):
    d = client.get("/api/community/topics", headers=h2).json()
    target = next(t for t in d["items"] if t["owner"] == "王建国")
    if target["joined"]:
        client.post(f"/api/community/topics/{target['id']}/join", headers=h2)
    r = client.post(f"/api/community/topics/{target['id']}/join", headers=h2).json()
    assert r["joined"] is True
    again = client.post(f"/api/community/topics/{target['id']}/join", headers=h2).json()
    assert again["joined"] is False


def test_owner_cannot_leave(client, h1):
    d = client.get("/api/community/topics", headers=h1).json()
    own = next(t for t in d["items"] if t["owner"] == "张明")
    assert client.post(f"/api/community/topics/{own['id']}/join",
                       headers=h1).status_code == 400


def test_post_requires_membership(client, h1):
    reg = client.post("/api/auth/register", json={
        "username": "newbie_member", "password": "Newbie@2026", "real_name": "新同学"})
    h = {"Authorization": "Bearer " + reg.json()["access_token"]}
    d = client.get("/api/community/topics", headers=h1).json()
    topic = next(t for t in d["items"] if t["owner"] == "陈静")
    r = client.post(f"/api/community/topics/{topic['id']}/posts", headers=h,
                    json={"content": "没加入应该发不了"})
    assert r.status_code == 403
    client.post(f"/api/community/topics/{topic['id']}/join", headers=h)
    ok = client.post(f"/api/community/topics/{topic['id']}/posts", headers=h,
                     json={"content": "加入后可以发帖", "competency_code": "KP-AI-03"})
    assert ok.status_code == 201


def test_comment_flow(client, h1):
    d = client.get("/api/community/topics", headers=h1).json()
    topic = next(t for t in d["items"] if t["owner"] == "张明")
    detail = client.get(f"/api/community/topics/{topic['id']}", headers=h1).json()
    if not detail["posts"]:
        client.post(f"/api/community/topics/{topic['id']}/posts", headers=h1,
                    json={"content": "第一条帖子"})
        detail = client.get(f"/api/community/topics/{topic['id']}", headers=h1).json()
    pid = detail["posts"][0]["id"]
    r = client.post(f"/api/community/posts/{pid}/comments", headers=h1,
                    json={"content": "补充一句"})
    assert r.status_code == 201
    after = client.get(f"/api/community/topics/{topic['id']}", headers=h1).json()
    assert any(c["content"] == "补充一句"
               for p in after["posts"] for c in p["comments"])


def test_topic_404(client, h1):
    assert client.get("/api/community/topics/99999", headers=h1).status_code == 404
    assert client.post("/api/community/topics/99999/posts", headers=h1,
                       json={"content": "测试内容"}).status_code == 404


def test_my_topics(client, h1):
    d = client.get("/api/community/my", headers=h1).json()
    assert d["owned"] and d["joined"]


def test_search_topics_by_post_content(client, h1):
    d = client.get("/api/community/topics", headers=h1).json()
    own = next(t for t in d["items"] if t["owner"] == "张明")
    client.post(f"/api/community/topics/{own['id']}/posts", headers=h1,
                json={"content": "唯一关键词 星尘测试"})
    r = client.get("/api/community/topics?q=星尘测试", headers=h1).json()
    assert any(t["id"] == own["id"] for t in r["items"])