"""学习目标与成长体系：目标设定、积分、连续天数、商城。"""
from __future__ import annotations


def _new_user(client, name):
    r = client.post("/api/auth/register", json={
        "username": name, "password": "Goal@2026", "real_name": name})
    assert r.status_code == 201
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def test_goal_options(client, h1):
    d = client.get("/api/goals/options", headers=h1).json()
    assert len(d["goals"]) == 5
    assert d["weekly_presets"] == [3, 5, 8, 12]
    assert {x["code"] for x in d["disciplines"]} >= {"软件", "AI", "硬件"}


def test_setup_goal_creates_plan(client, h2):
    r = client.post("/api/goals/setup", headers=h2, json={
        "goal": "job", "weekly_hours": 8, "level": "foundation",
        "primary": "硬件", "secondary": ["系统云"]})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["goal_label"] == "求职冲刺"
    assert d["total_weeks"] >= 1 and d["steps_count"] >= 1
    assert d["first_step"] and d["first_step"]["step_type"] == "course"
    me = client.get("/api/auth/me", headers=h2).json()
    assert me["goal"] == "job" and me["weekly_hours"] == 8
    assert me["primary_discipline"] == "硬件"


def test_overview_shape(client, h1):
    d = client.get("/api/goals/overview", headers=h1).json()
    assert d["gamify"]["points"] >= 0
    assert d["gamify"]["level"] >= 1
    assert len(d["week"]) == 7
    assert d["today"]["target"] >= 1
    assert d["rewards"] and d["logs"]
    assert len(d["disciplines"]) == 4


def test_checkin_once_per_day(client):
    h = _new_user(client, "checkin_user")
    first = client.get("/api/goals/overview", headers=h).json()
    assert first["gamify"]["checkin_points"] == 5
    assert first["gamify"]["streak"] == 1
    second = client.get("/api/goals/overview", headers=h).json()
    assert second["gamify"]["checkin_points"] == 0
    assert second["gamify"]["streak"] == 1


def test_redeem_reward(client, h1):
    d = client.get("/api/goals/overview", headers=h1).json()
    reward = next(r for r in d["rewards"] if r["affordable"] and not r["owned"])
    before = d["gamify"]["points"]
    r = client.post("/api/goals/redeem", headers=h1, json={"reward_id": reward["id"]})
    assert r.status_code == 200, r.text
    assert r.json()["points"] == before - reward["cost"]
    again = client.post("/api/goals/redeem", headers=h1, json={"reward_id": reward["id"]})
    assert again.status_code == 409


def test_redeem_insufficient(client):
    h = _new_user(client, "poor_user")
    d = client.get("/api/goals/overview", headers=h).json()
    target = next(r for r in d["rewards"] if not r["affordable"])
    r = client.post("/api/goals/redeem", headers=h, json={"reward_id": target["id"]})
    assert r.status_code == 400


def test_lesson_completion_awards_points(client):
    h = _new_user(client, "points_user")
    me = client.get("/api/auth/me", headers=h).json()
    course = client.get("/api/courses/1", headers=h).json()
    lesson = course["chapters"][0]["lessons"][0]["id"]
    client.post("/api/courses/1/enroll", headers=h)
    r = client.post(f"/api/lessons/{lesson}/complete", headers=h).json()
    assert r["points_gained"] >= 10
    assert r["streak"] >= 1
    after = client.get("/api/auth/me", headers=h).json()
    assert after["points"] == me["points"] + r["points_gained"]


def test_quiz_rewards_points(client):
    h = _new_user(client, "quiz_points")
    course = client.get("/api/courses/1", headers=h).json()
    lesson = course["chapters"][0]["lessons"][2]["id"]
    q = client.get(f"/api/lessons/{lesson}/quiz", headers=h).json()
    answers = {str(x["id"]): [1] for x in q["questions"]}
    r = client.post(f"/api/lessons/{lesson}/quiz", headers=h, json={"answers": answers}).json()
    assert r["pct"] == 100
    assert r["points_gained"] == 10


def test_workbench_gamify(client, h1):
    d = client.get("/api/workbench", headers=h1).json()
    g = d["gamify"]
    assert {"points", "level", "streak", "best_streak"} <= set(g)
