def test_ai_review_analyzes_code(client, ht):
    good = client.post("/api/admin/ai/review", headers=ht, json={
        "task_title": "编程作业：统计字符", "kind": "code", "language": "python",
        "code": "def count_chars(s):\n    if not s:\n        return {}\n    d = {}\n    for ch in s:\n        d[ch] = d.get(ch, 0) + 1\n    return d\n"})
    assert good.status_code == 200, good.text
    g = good.json()
    assert g["score"] >= 75
    assert any("空" in c or "遍历" in c for c in g["comments"])

    bad = client.post("/api/admin/ai/review", headers=ht, json={
        "task_title": "编程作业：统计字符", "kind": "code", "language": "python",
        "code": "def count_chars(s):\n    return {c: s.count(c) for c in s}\n"})
    b = bad.json()
    assert b["score"] < g["score"]
    assert any("count" in c or "O(n" in c for c in b["comments"])


def test_ai_review_mentions_attachment(client, ht):
    r = client.post("/api/admin/ai/review", headers=ht, json={
        "task_title": "实验报告", "content": "完成了环境准备并验证结果",
        "attachment_name": "report.pdf"})
    assert any("附件" in c for c in r.json()["comments"])
