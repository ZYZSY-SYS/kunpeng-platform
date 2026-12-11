"""岗位匹配与投递。"""
from __future__ import annotations


def test_job_list_sorted_by_match(client, h1):
    d = client.get("/api/jobs", headers=h1).json()
    matches = [j["match"] for j in d["items"]]
    assert matches == sorted(matches, reverse=True)
    assert d["stats"]["total"] >= 9


def test_job_detail_match(client, h1):
    d = client.get("/api/jobs/1", headers=h1).json()
    assert d["match_detail"]["required"] == 4
    assert len(d["requirements"]) == 4
    assert any(r["status"] == "缺失" for r in d["requirements"])
    assert d["gap_courses"], "应推荐补差距的课程"


def test_job_detail_requirements_have_learning_links(client, h1):
    """每条能力要求都要挂上可学的课程与学习资源。"""
    d = client.get("/api/jobs/1", headers=h1).json()
    rows = {r["code"]: r for r in d["requirements"]}
    mig = rows["KP-MIG-01"]
    assert mig["courses"], "能力要求应挂课程"
    assert mig["resources"], "能力要求应挂学习资源"
    assert all("url" in x and x["url"].startswith("http") for x in mig["resources"])
    assert rows["KP-SYS-01"]["courses"][0]["title"]


def test_job_detail_public_learning_links(client):
    """未登录也能看到学习链接，但没有个人分数。"""
    d = client.get("/api/jobs/1").json()
    assert all(r["courses"] for r in d["requirements"])
    assert all(r["have"] == 0 for r in d["requirements"])


def test_job_filter_city(client, h1):
    d = client.get("/api/jobs?city=深圳", headers=h1).json()
    assert all(j["city"] == "深圳" for j in d["items"])


def test_apply_duplicate(client, h2):
    first = client.post("/api/jobs/5/apply", json={"note": "试试"}, headers=h2)
    assert first.status_code == 201
    assert first.json()["match_snapshot"].count("/") == 1
    again = client.post("/api/jobs/5/apply", json={}, headers=h2)
    assert again.status_code == 409


def test_my_applications(client, h2):
    d = client.get("/api/jobs/my/applications", headers=h2).json()
    assert d["items"]
    assert any(i["application"]["match_snapshot"] for i in d["items"])


def test_withdraw_rules(client, h2):
    apps = client.get("/api/jobs/my/applications", headers=h2).json()["items"]
    target = next(a for a in apps if a["application"]["status"] == "已投递")
    assert client.delete(f"/api/jobs/applications/{target['application']['id']}",
                         headers=h2).status_code == 200


def test_withdraw_blocked(client, h1):
    apps = client.get("/api/jobs/my/applications", headers=h1).json()["items"]
    interviewing = next(a for a in apps if a["application"]["status"] == "面试中")
    assert client.delete(f"/api/jobs/applications/{interviewing['application']['id']}",
                         headers=h1).status_code == 400


def test_jobs_public_without_login(client):
    """岗位列表对未登录开放，匹配度为 0，不泄露个人数据。"""
    d = client.get("/api/jobs")
    assert d.status_code == 200
    body = d.json()
    assert body["stats"]["total"] >= 9
    assert all(j["match"] == 0 and j["applied"] is False for j in body["items"])
