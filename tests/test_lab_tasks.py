def _png(client, h1, name="cp.png"):
    return client.post("/api/uploads", headers=h1,
                       files={"file": (name, b"\x89PNG\r\n\x1a\n" + b"0" * 32, "image/png")}).json()["url"]


def test_lab_task_requirement_scoring(client, h1):
    tasks = client.get("/api/hardware/lab-tasks?category=network").json()["items"]
    assert tasks, "缺少实验任务种子"
    t = tasks[0]
    assert t["requirements"] and t["checkpoints"]

    pkt = client.post("/api/uploads", headers=h1,
                      files={"file": ("demo.pkt", b"PKT", "application/octet-stream")}).json()["url"]
    cps = [_png(client, h1, f"cp{i}.png") for i in range(len(t["checkpoints"]))]

    sub = client.post("/api/hardware/submissions", headers=h1, json={
        "title": t["title"], "lab_task_id": t["id"], "mode": "practice",
        "program_file": pkt, "checkpoints": cps,
        "description": "已完成 VLAN 路由 网关 配置并 ping 验证"})
    assert sub.status_code == 201, sub.text
    chk = client.post(f"/api/hardware/submissions/{sub.json()['id']}/ai-check", headers=h1)
    assert chk.status_code == 200, chk.text
    fb = chk.json()["feedback"]
    assert fb["requirements"]
    assert chk.json()["score"] >= 80
    rec = [r for r in fb["requirements"] if "录屏" in r["label"]]
    assert rec and rec[0]["met"] is None

    sub2 = client.post("/api/hardware/submissions", headers=h1, json={
        "title": t["title"] + " 面试", "lab_task_id": t["id"], "mode": "interview",
        "program_file": pkt, "checkpoints": cps,
        "description": "VLAN 路由 网关"})
    chk2 = client.post(f"/api/hardware/submissions/{sub2.json()['id']}/ai-check", headers=h1)
    fb2 = chk2.json()["feedback"]
    rec2 = [r for r in fb2["requirements"] if "录屏" in r["label"]]
    assert rec2 and rec2[0]["met"] is False
    assert chk2.json()["score"] < 100
