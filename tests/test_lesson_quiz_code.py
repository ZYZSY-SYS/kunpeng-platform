import json


def _make_course(client, ht):
    quiz = {"questions": [
        {"stem": "鲲鹏处理器采用的指令集是？", "options": ["x86", "ARM", "RISC-V", "MIPS"], "answer": 1},
        {"stem": "迁移前首先要做的是？", "options": ["直接上线", "依赖扫描与评估", "回滚", "压测"], "answer": 1},
    ]}
    r = client.post("/api/admin/courses", headers=ht, json={
        "title": "习题与代码作业课程", "domain": "系统", "kind": "理论", "hours": 2,
        "chapters": [
            {"title": "第一章", "lessons": [
                {"title": "随堂习题", "kind": "quiz", "duration_min": 10,
                 "content": "请完成习题", "quiz_json": json.dumps(quiz, ensure_ascii=False)}]},
            {"title": "第二章", "lessons": [
                {"title": "代码作业", "kind": "code", "duration_min": 20,
                 "content": "在沙盒中实现", "sandbox_task_id": "SB-4"}]},
        ]})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_authored_quiz_and_code_lesson(client, ht, ha, h1):
    cid = _make_course(client, ht)
    client.patch(f"/api/admin/courses/{cid}/status", headers=ha, json={"status": "published"})
    detail = client.get(f"/api/courses/{cid}", headers=h1).json()
    lessons = [l for ch in detail["chapters"] for l in ch["lessons"]]
    quiz_ls = next(l for l in lessons if l["kind"] == "quiz")
    code_ls = next(l for l in lessons if l["kind"] == "code")

    q = client.get(f"/api/lessons/{quiz_ls['id']}/quiz", headers=h1).json()
    assert len(q["questions"]) == 2
    assert q["questions"][0]["stem"].startswith("鲲鹏")
    r = client.post(f"/api/lessons/{quiz_ls['id']}/quiz", headers=h1,
                    json={"answers": {"1": [1], "2": [1]}})
    assert r.status_code == 200, r.text
    assert r.json()["pct"] == 100

    code_detail = client.get(f"/api/lessons/{code_ls['id']}", headers=h1).json()
    assert code_detail["lesson"]["sandbox"]["id"] == "SB-4"
