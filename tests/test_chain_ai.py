"""知识链与 AI 助教。"""
from __future__ import annotations


def test_chain_states(client, h1):
    d = client.get("/api/chain", headers=h1).json()
    assert d["stats"]["total"] == 26
    assert d["stats"]["lit"] >= 1
    states = {n["state"] for n in d["nodes"]}
    assert "lit" in states
    # 没有前置的第一层知识点应为可点亮或已点亮
    root = [n for n in d["nodes"] if not n["prereqs"]]
    assert root and all(n["state"] in ("lit", "open") for n in root)


def test_chain_locked_has_prereqs(client, h1):
    d = client.get("/api/chain", headers=h1).json()
    locked = [n for n in d["nodes"] if n["state"] == "locked"]
    assert locked
    assert all(any(not p["lit"] for p in n["prereqs"]) for n in locked)


def test_chain_requires_login(client):
    assert client.get("/api/chain").status_code == 401


def test_ai_ask_finds_answer(client, h1):
    r = client.post("/api/community/ask", headers=h1,
                    json={"content": "索引为什么没有生效，最左前缀是什么"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert "索引" in d["answer"] or "前缀" in d["answer"]
    assert isinstance(d["related"], list)


def test_ai_post_reply(client, h1):
    topic = client.get("/api/community/topics", headers=h1).json()["items"][0]
    client.post(f"/api/community/topics/{topic['id']}/join", headers=h1)
    r = client.post(f"/api/community/topics/{topic['id']}/posts?ask_ai=1", headers=h1,
                    json={"content": "主备切换后为什么连不上？", "competency_code": "KP-DB-04"})
    assert r.status_code == 201, r.text
    assert r.json()["ai_reply"], "应生成 AI 回复"
    detail = client.get(f"/api/community/topics/{topic['id']}", headers=h1).json()
    authors = [c["author"] for p in detail["posts"] for c in p["comments"]]
    assert "AI 助教" in authors
