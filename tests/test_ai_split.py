def test_ai_split_course(client, ht):
    r = client.post("/api/admin/courses/ai-split", headers=ht, json={
        "title": "应用 x86→鲲鹏迁移全流程", "summary": "迁移评估与适配",
        "hours": 24, "level": "进阶", "domain": "迁移"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert len(d["chapters"]) >= 4
    assert all(ch["lessons"] for ch in d["chapters"])
    assert all(l["duration_min"] >= 10 for ch in d["chapters"] for l in ch["lessons"])


def test_ai_split_requires_teacher(client, h1):
    r = client.post("/api/admin/courses/ai-split", headers=h1, json={"title": "测试课程"})
    assert r.status_code == 403
