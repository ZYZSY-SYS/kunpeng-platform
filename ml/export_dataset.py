# -*- coding: utf-8 -*-
"""导出平台 AI 面试数据，用于训练/评测面试模型。

输出：
  ml/data/interview_sft.jsonl   指令微调样本（题目生成/评分/追问）
  ml/data/interview_stats.json  数据统计
用法：
  python ml/export_dataset.py
"""
import json
import pathlib
import sqlite3
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "db" / "kunpeng.db"
OUT = ROOT / "ml" / "data"
OUT.mkdir(parents=True, exist_ok=True)

SYSTEM = ("你是鲲鹏人才培养平台的 AI 面试官，负责按岗位和技术方向出题、追问、"
          "按评分要点打分，并给出可执行的评语。")

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row

sessions = con.execute("""
    select s.*, u.real_name as candidate, j.title as job_title
    from interview_sessions s
    join users u on u.id = s.user_id
    left join jobs j on j.id = s.job_id
    order by s.id
""").fetchall()

rows = []
stats = Counter()
for s in sessions:
    turns = con.execute("select * from interview_turns where session_id=? order by id",
                        (s["id"],)).fetchall()
    answered = [t for t in turns if t["answer"] and not t["is_followup"]]
    stats["sessions"] += 1
    stats["turns"] += len(turns)
    stats["answered"] += len(answered)
    for t in turns:
        if not t["answer"]:
            continue
        instruction = (
            f"岗位：{s['job_title'] or '通用'}；方向：{s['title']}；"
            f"面试题（{t['category']}）：{t['question']}"
        )
        label = {
            "score": t["score"],
            "feedback": t["feedback"] or "",
            "is_followup": bool(t["is_followup"]),
        }
        rows.append({
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": instruction + "\n\n候选人回答：" + t["answer"]},
                {"role": "assistant", "content": json.dumps(label, ensure_ascii=False)},
            ],
            "meta": {"session": s["id"], "job": s["job_title"], "candidate": s["candidate"],
                     "category": t["category"]},
        })
    if s["report"]:
        rows.append({
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"请基于以下面试记录写面试报告与录用建议：\n" + json.dumps(
                    [{"q": t["question"], "a": t["answer"], "score": t["score"]} for t in turns],
                    ensure_ascii=False)},
                {"role": "assistant", "content": s["report"]},
            ],
            "meta": {"session": s["id"], "task": "report"},
        })

with (OUT / "interview_sft.jsonl").open("w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

stats = dict(stats)
stats["sft_rows"] = len(rows)
stats["scored_turns"] = sum(1 for r in rows if '"score"' in r["messages"][2]["content"])
(OUT / "interview_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
print("sessions:", stats["sessions"], "turns:", stats["turns"],
      "answered:", stats["answered"], "sft rows:", stats["sft_rows"])
print("sample:", json.dumps(rows[0], ensure_ascii=False)[:300] if rows else "no data")
