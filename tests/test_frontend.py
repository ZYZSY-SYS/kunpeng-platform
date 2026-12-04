"""前端与文档入口。"""
from __future__ import annotations


def test_portal(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "鲲鹏创新人才" in r.text
    assert "/assets/app.js" in r.text


def test_admin_page(client):
    r = client.get("/admin")
    assert r.status_code == 200
    assert "/assets/admin.js" in r.text


def test_app_js(client):
    js = client.get("/assets/app.js").text
    for token in ("viewHome", "radarSvg", "viewWorkbench", "viewResources", "loginModal"):
        assert token in js


def test_header_login(client):
    """顶部导航需有登录入口，内容公开浏览。"""
    html = client.get("/").text
    assert "/assets/app.js" in html
    js = client.get("/assets/app.js").text
    assert "login-btn" in js and "site-head" in js


def test_admin_js(client):
    js = client.get("/assets/admin.js").text
    for token in ("viewOverview", "mappingEditor", "viewStudents"):
        assert token in js


def test_css(client):
    css = client.get("/assets/app.css").text
    assert "--red" in css and "--navy" in css


def test_openapi(client):
    paths = client.get("/openapi.json").json()["paths"]
    for p in ("/api/workbench", "/api/competencies", "/api/path",
              "/api/courses", "/api/jobs", "/api/admin/overview"):
        assert p in paths
