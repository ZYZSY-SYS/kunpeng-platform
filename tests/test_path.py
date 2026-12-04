"""路径引擎：缺口、选课、周次、里程碑检查点。"""
from __future__ import annotations

import math


def test_path_for_job_reachable(client, h1):
    d = client.post("/api/path", json={"target_type": "job", "target_id": 1,
                                       "weekly_hours": 8}, headers=h1).json()
    s = d["summary"]
    assert s["reachable"] is True
    assert s["steps_count"] >= 2
    assert all(g["met"] for g in s["gaps"])


def test_weeks_formula(client, h1):
    d = client.post("/api/path", json={"target_type": "job", "target_id": 1,
                                       "weekly_hours": 8}, headers=h1).json()
    courses = [s for s in d["steps"] if s["step_type"] == "course"]
    for c in courses:
        assert c["weeks"] == max(1, math.ceil(c["hours"] / 8))
    assert d["summary"]["total_weeks"] == sum(c["weeks"] for c in courses)


def test_milestone_checkpoint_inserted(client, h1):
    d = client.post("/api/path", json={"target_type": "milestone", "target_id": 3,
                                       "weekly_hours": 6}, headers=h1).json()
    types = [s["step_type"] for s in d["steps"]]
    assert "course" in types
    assert "milestone" in types


def test_path_reason_mentions_codes(client, h1):
    d = client.post("/api/path", json={"target_type": "job", "target_id": 1,
                                       "weekly_hours": 10}, headers=h1).json()
    first = next(s for s in d["steps"] if s["step_type"] == "course")
    assert "KP-" in first["reason"]


def test_path_weekly_hours_validation(client, h1):
    assert client.post("/api/path", json={"target_type": "job", "target_id": 1,
                                          "weekly_hours": 1}, headers=h1).status_code == 422


def test_path_invalid_target(client, h1):
    assert client.post("/api/path", json={"target_type": "job", "target_id": 999,
                                          "weekly_hours": 6}, headers=h1).status_code == 400


def test_path_latest(client, h1):
    client.post("/api/path", json={"target_type": "job", "target_id": 2,
                                   "weekly_hours": 6}, headers=h1)
    d = client.get("/api/path/latest", headers=h1).json()
    assert d["plan"]["summary"]["target_id"] == 2
    assert d["plan"]["steps"]


def test_workbench(client, h1):
    d = client.get("/api/workbench", headers=h1).json()
    assert len(d["radar"]) == 26
    assert d["stats"]["avg_score"] > 0
    assert d["nearest_milestone"] is not None
    assert d["next_actions"]
