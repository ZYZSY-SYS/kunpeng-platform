"""内置 Agent：上下文与问答。"""
from __future__ import annotations


def test_agent_context_course(client, h1):
    d = client.get("/api/agent/context?page=course&page_id=1", headers=h1).json()
    assert "课程" in d["title"]
    assert d["prompts"]


def test_agent_ask_next_step(client, h1):
    d = client.post("/api/agent/ask", headers=h1,
                    json={"message": "我下一步学什么", "page": "home", "page_id": 0}).json()
    assert d["reply"]
    assert d["actions"]


def test_agent_ask_path(client, h1):
    d = client.post("/api/agent/ask", headers=h1,
                    json={"message": "怎么生成学习路径"}).json()
    assert "路径" in d["reply"]


def test_agent_requires_login(client):
    assert client.get("/api/agent/context?page=home").status_code == 401


def test_insight_course(client, h1):
    d = client.get("/api/agent/insight?page=course&page_id=1", headers=h1).json()
    assert "课程分析" in d["title"]
    assert d["bullets"] and d["actions"]


def test_insight_career(client, h1):
    d = client.get("/api/agent/insight?page=career", headers=h1).json()
    assert "求职分析" in d["title"]
    assert "匹配" in d["summary"]

def test_voice_status(client):
    d = client.get("/api/voice/status").json()
    assert d["chosen"] == "silero_vad"
    assert {"sensevoice", "kokoro"} <= {p["id"] for p in d["providers"]}
    assert "fallback" in d