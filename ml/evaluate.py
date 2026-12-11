# -*- coding: utf-8 -*-
"""面试数据体检与规则基线评测（不需要 GPU）。

用法：
    python ml/evaluate.py
输出：
    ml/data/eval_report.json
"""
import json
import pathlib
import statistics

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "ml" / "data"
rows = []
with (DATA / "interview_sft.jsonl").open(encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            rows.append(json.loads(line))

scores = []
cats = {}
for r in rows:
    try:
        payload = json.loads(r["messages"][2]["content"])
    except Exception:
        payload = {}
    if isinstance(payload.get("score"), (int, float)):
        scores.append(payload["score"])
    cat = r.get("meta", {}).get("category", "?")
    cats[cat] = cats.get(cat, 0) + 1

report = {
    "rows": len(rows),
    "sessions": len({r["meta"].get("session") for r in rows if r.get("meta")}),
    "answered": len(scores),
    "score_mean": round(statistics.mean(scores), 1) if scores else None,
    "score_min": min(scores) if scores else None,
    "score_max": max(scores) if scores else None,
    "categories": cats,
    "coverage": {
        "report_samples": sum(1 for r in rows if r.get("meta", {}).get("task") == "report"),
    },
    "note": "用于训练前评估数据量与分布；真实面试数据需脱敏后扩充。",
}
(DATA / "eval_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
