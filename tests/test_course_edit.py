def test_teacher_can_update_course(client, ht):
    r = client.post("/api/admin/courses", headers=ht, json={
        "title": "可编辑课程", "domain": "系统", "kind": "理论", "hours": 2,
        "chapters": [{"title": "第一章", "lessons": [
            {"title": "课时一", "kind": "doc", "duration_min": 10, "content": "内容"}]}]})
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    up = client.put(f"/api/admin/courses/{cid}", headers=ht, json={
        "title": "可编辑课程-改", "domain": "系统", "kind": "理论", "hours": 3,
        "chapters": [{"title": "新第一章", "lessons": [
            {"title": "新课时", "kind": "doc", "duration_min": 12, "content": "新内容"}]}]})
    assert up.status_code == 200, up.text
    d = client.get(f"/api/admin/courses/{cid}", headers=ht).json()
    assert d["title"] == "可编辑课程-改"
    assert d["chapters"][0]["title"] == "新第一章"


def test_admin_course_view(client, ht):
    d = client.get("/api/admin/courses/1/admin-view", headers=ht).json()
    assert d["title"] and d["chapters"]
