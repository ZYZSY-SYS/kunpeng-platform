def test_teacher_grade_submission(client, ht, h1):
    tasks = client.get("/api/admin/tasks", headers=ht).json()["items"]
    t = next(x for x in tasks if x["title"] == "编程作业：统计字符")
    subs = client.get(f"/api/admin/tasks/{t['id']}/submissions", headers=ht).json()["items"]
    assert len(subs) >= 2
    sid = subs[0]["id"]
    r = client.patch(f"/api/admin/submissions/{sid}/grade", headers=ht,
                     json={"score": 88, "comment": "结构清晰，建议补边界用例"})
    assert r.status_code == 200, r.text
    assert r.json()["score"] == 88
    after = client.get(f"/api/admin/tasks/{t['id']}/submissions", headers=ht).json()["items"]
    row = next(x for x in after if x["id"] == sid)
    assert row["score"] == 88 and "边界" in row["comment"]


def test_student_sees_grade(client, ht, h1):
    tasks = client.get("/api/admin/tasks", headers=ht).json()["items"]
    t = next(x for x in tasks if x["title"] == "编程作业：统计字符")
    detail = client.get(f"/api/messages/tasks/{t['id']}", headers=h1).json()
    assert detail["submission"] is not None
    assert "score" in detail["submission"]
