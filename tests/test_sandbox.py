def test_sandbox_list_and_ai(client, h1):
    d = client.get("/api/sandbox/tasks").json()
    assert len(d["items"]) >= 3
    t = client.get("/api/sandbox/tasks/SB-1").json()
    assert t["fn"] == "countChars" and len(t["tests"]) == 3
    ans = client.post("/api/sandbox/ai", headers=h1,
                      json={"task_id": "SB-1", "code": "", "mode": "answer"}).json()
    assert "countChars" in ans["answer"]
    guide = client.post("/api/sandbox/ai", headers=h1,
                        json={"task_id": "SB-1", "code": t["starter"], "mode": "guide"}).json()
    assert guide["hints"]


def test_sandbox_submit_creates_evidence(client, h1):
    r = client.post("/api/sandbox/submit", headers=h1,
                    json={"task_id": "SB-1", "code": "x", "passed": 3, "total": 3}).json()
    assert r["score"] == 100 and r["evidence_created"] is True
    again = client.post("/api/sandbox/submit", headers=h1,
                        json={"task_id": "SB-1", "code": "x", "passed": 3, "total": 3}).json()
    assert again["score"] == 100
    low = client.post("/api/sandbox/submit", headers=h1,
                      json={"task_id": "SB-2", "code": "x", "passed": 0, "total": 3}).json()
    assert low["score"] == 0 and low["evidence_created"] is False

def test_sandbox_blocks_dangerous_code(client, h1):
    r = client.post("/api/sandbox/run", headers=h1,
                    json={"task_id": "SB-4", "code": "open('/etc/passwd').read()"})
    assert r.status_code == 400
    r2 = client.post("/api/sandbox/run", headers=h1,
                     json={"task_id": "SB-4", "code": "import os\nos.system('whoami')"})
    assert r2.status_code == 400


def test_sandbox_ai_merged_sections(client, h1):
    d = client.post("/api/sandbox/ai", headers=h1,
                    json={"task_id": "SB-1", "code": "function countChars(s) {}",
                          "mode": "guide", "passed": 0, "total": 3}).json()
    assert d["title"] == "检查代码与思路"
    assert d["issues"] and d["hints"] and d["advice"]