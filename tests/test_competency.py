"""能力项与证据口径。"""
from __future__ import annotations


def test_competency_list(client, h1):
    d = client.get("/api/competencies", headers=h1).json()
    assert len(d["items"]) == 26
    assert d["stats"]["total"] == 26
    assert len(d["domains"]) == 5


def test_scores_follow_evidence(client, h1):
    d = client.get("/api/competencies", headers=h1).json()
    by_code = {i["code"]: i for i in d["items"]}
    # 张明完成 K-C1（SYS-01 40）与 K-C2（SYS-01 30）→ 70
    assert by_code["KP-SYS-01"]["score"] == 70
    assert by_code["KP-SYS-01"]["level_of"] == "熟练"
    assert by_code["KP-SYS-02"]["score"] == 50
    assert by_code["KP-MIG-02"]["score"] == 0


def test_competency_detail(client, h1):
    d = client.get("/api/competencies/KP-SYS-01", headers=h1).json()
    assert d["item"]["code"] == "KP-SYS-01"
    assert d["evidences"], "应有证据记录"
    assert d["covered_by"], "应有覆盖课程"
    assert any(c["finished"] for c in d["covered_by"])


def test_competency_detail_404(client, h1):
    assert client.get("/api/competencies/KP-XXX", headers=h1).status_code == 404


def test_prereq_of_migration(client, h1):
    d = client.get("/api/competencies/KP-MIG-02", headers=h1).json()
    assert "KP-MIG-01" in d["prereqs"]


def test_competency_public_anonymous(client):
    """未登录也能看能力地图，但分数为 0、无证据。"""
    d = client.get("/api/competencies").json()
    assert len(d["items"]) == 26
    assert all(i["score"] == 0 for i in d["items"])
    assert d["stats"]["avg"] == 0

    detail = client.get("/api/competencies/KP-SYS-01").json()
    assert detail["item"]["score"] == 0
    assert detail["evidences"] == []
    assert detail["resources"], "资源对未登录也应可见"


def test_evidence_source_types(client, h1):
    d = client.get("/api/competencies/KP-PERF-03", headers=h1).json()
    assert any(e["source_type"] == "manual" for e in d["evidences"])
