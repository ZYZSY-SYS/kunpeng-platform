"""pytest 夹具：临时 SQLite + 种子数据 + 各角色登录头。"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

_TMP = pathlib.Path(tempfile.mkdtemp(prefix="kp_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"
os.environ["SECRET_KEY"] = "test-secret"
os.environ["LLM_API_KEY"] = ""

import pytest  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def prepared_db():
    from init_db import seed
    seed()
    yield


@pytest.fixture(scope="session")
def app():
    from backend.app.main import app as fastapi_app
    return fastapi_app


@pytest.fixture(scope="session")
def client(app):
    from fastapi.testclient import TestClient
    return TestClient(app)


def _login(client, username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture(scope="session")
def h1(client):
    return _login(client, "student01", "Student@2026")


@pytest.fixture(scope="session")
def h2(client):
    return _login(client, "student02", "Student@2026")


@pytest.fixture(scope="session")
def ht(client):
    return _login(client, "teacher01", "Teacher@2026")


@pytest.fixture(scope="session")
def ha(client):
    return _login(client, "admin", "Admin@2026")

@pytest.fixture(scope="session")
def hr_token(client):
    return _login(client, "hr01", "Hr@2026")
