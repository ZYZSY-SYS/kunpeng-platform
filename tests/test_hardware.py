import io
import zipfile


def _zip(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, content in files.items():
            z.writestr(name, content)
    return buf.getvalue()


def test_hardware_assignment_kind(client, ht):
    r = client.post("/api/admin/assignments", headers=ht, json={
        "title": "工程作业测试", "description": "上传电路与程序", "kind": "hardware"})
    assert r.status_code == 200, r.text
    rows = client.get("/api/admin/assignments", headers=ht).json()["items"]
    row = next(x for x in rows if x["id"] == r.json()["id"])
    assert row["kind"] == "hardware"


def test_professional_formats_upload(client, h1):
    for name, content in [("topo.pkt", b"PKT"), ("proj.epro", b"EPRO"),
                          ("design.circ", b"<circuit/>"), ("topo.topo", b"<topo/>")]:
        r = client.post("/api/uploads", headers=h1,
                        files={"file": (name, content, "application/octet-stream")})
        assert r.status_code == 200, (name, r.text)


def test_hardware_submission_ai_check(client, h1, hr_token):
    img = client.post("/api/uploads", headers=h1,
                      files={"file": ("c.png", b"\x89PNG\r\n\x1a\n" + b"0" * 64, "image/png")})
    assert img.status_code == 200, img.text
    net = client.post("/api/uploads", headers=h1,
                      files={"file": ("net.net", b"R1 in out 10k\nC1 out gnd 1u\n" * 6, "text/plain")})
    assert net.status_code == 200, net.text
    prog = client.post("/api/uploads", headers=h1,
                       files={"file": ("prog.zip", _zip({"main.c": "#include <stdio.h>\nint main(){return 0;}"}),
                                       "application/zip")})
    assert prog.status_code == 200, prog.text

    sub = client.post("/api/hardware/submissions", headers=h1, json={
        "title": "AI 检测测试", "circuit_image": img.json()["url"],
        "netlist_file": net.json()["url"], "program_file": prog.json()["url"],
        "software": "KiCad 8",
        "links": "https://example.com/report.pdf",
        "description": "电路由运放和电阻组成，关键器件 LM358，通过网表连接并验证功能。"})
    assert sub.status_code == 201, sub.text
    sid = sub.json()["id"]

    chk = client.post(f"/api/hardware/submissions/{sid}/ai-check", headers=h1)
    assert chk.status_code == 200, chk.text
    d = chk.json()
    assert d["score"] > 0
    assert d["feedback"]["dimensions"]
    assert d["status"] == "checked"
    assert d["software"] == "KiCad 8"

    allrows = client.get("/api/hardware/all", headers=hr_token).json()["items"]
    assert any(x["id"] == sid for x in allrows)
