"""AI 面试：开始、追问、报告。"""
from __future__ import annotations

LONG = ("首先我做了需求拆解，其次设计了方案并落地，遇到的问题是数据不一致，"
        "我通过对比日志定位到原因，最后结果是准确率从 70% 提升到 92%，"
        "并对整个流程做了复盘和数据记录。")


def test_interview_start(client, h1):
    d = client.post("/api/interview/start", headers=h1, json={"job_id": 1}).json()
    assert d["type"] == "question"
    assert d["question"]["idx"] == 1
    assert d["question"]["total"] >= 5
    assert "自我介绍" in d["question"]["q"]


def test_short_answer_gets_followup(client, h1):
    d = client.post("/api/interview/start", headers=h1, json={}).json()
    sid = d["session_id"]
    r = client.post(f"/api/interview/{sid}/answer", headers=h1,
                    json={"answer": "做过"}).json()
    assert r["type"] == "followup"
    assert r["feedback"]["score"] < 60


def test_full_interview_report(client, h1):
    d = client.post("/api/interview/start", headers=h1, json={"job_id": 1}).json()
    sid = d["session_id"]
    st = d
    for _ in range(30):
        if st["type"] == "done":
            break
        st = client.post(f"/api/interview/{sid}/answer", headers=h1,
                         json={"answer": LONG}).json()
    assert st["type"] == "done"
    rep = st["report"]
    assert 0 <= rep["score"] <= 100
    assert rep["by_category"]
    assert rep["advice"]
    assert len(rep["turns"]) >= 7


def test_report_endpoint(client, h1):
    d = client.post("/api/interview/start", headers=h1, json={}).json()
    sid = d["session_id"]
    st = d
    for _ in range(30):
        if st["type"] == "done":
            break
        st = client.post(f"/api/interview/{sid}/answer", headers=h1,
                         json={"answer": LONG}).json()
    rep = client.get(f"/api/interview/{sid}/report", headers=h1).json()
    assert rep["score"] >= 0


def test_interview_requires_login(client):
    assert client.get("/api/interview/options").status_code == 401
