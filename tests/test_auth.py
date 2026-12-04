"""认证与账号。"""
from __future__ import annotations


def test_health(client):
    d = client.get("/api/health").json()
    assert d["status"] == "ok" and d["db"] is True


def test_login_ok(client):
    d = client.post("/api/auth/login", json={"username": "student01",
                                             "password": "Student@2026"}).json()
    assert d["user"]["name"] == "张明"
    assert d["user"]["role"] == "student"
    assert d["access_token"]


def test_login_wrong(client):
    assert client.post("/api/auth/login", json={"username": "student01",
                                                "password": "bad-pass"}).status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me(client, h1):
    d = client.get("/api/auth/me", headers=h1).json()
    assert d["username"] == "student01"
    assert d["competencies"] >= 1


def test_register_and_login(client):
    r = client.post("/api/auth/register", json={"username": "kp_new", "password": "New@2026",
                                                "real_name": "新同学"})
    assert r.status_code == 201
    assert r.json()["user"]["role"] == "student"
    assert client.post("/api/auth/login", json={"username": "kp_new",
                                                "password": "New@2026"}).status_code == 200


def test_register_duplicate(client):
    assert client.post("/api/auth/register", json={
        "username": "kp_new", "password": "New@2026", "real_name": "重复"}).status_code == 409
