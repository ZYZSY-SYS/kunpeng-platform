def test_text_only_course_can_publish(client, ht):
    r = client.post("/api/admin/courses", headers=ht, json={
        "title": "纯文字课程", "domain": "系统", "kind": "理论", "hours": 2,
        "chapters": [{"title": "第一章", "lessons": [
            {"title": "讲义课时", "kind": "doc", "duration_min": 10,
             "content": "只有文字内容，没有视频和文档附件"}]}]})
    assert r.status_code == 201, r.text
