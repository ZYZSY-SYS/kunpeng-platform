# -*- coding: utf-8 -*-
"""面试 SFT 数据体检：条数、方向分布、分数分布、重复率、长度、schema 合法性。

默认检查：
    ml/data/interview_sft.jsonl   （平台真实导出，可能只有 1 条）
    ml/data/synthetic_sft.jsonl   （合成冷启动数据）
输出：
    终端报告 + ml/data/dataset_health.json

用法：
    python ml/check_dataset.py
    python ml/check_dataset.py --files ml/data/synthetic_sft.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import statistics
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_FILES = [
    ROOT / "ml" / "data" / "interview_sft.jsonl",
    ROOT / "ml" / "data" / "synthetic_sft.jsonl",
]

DIR_RE = re.compile(r"方向：([^；\n]+)")
Q_RE = re.compile(r"面试题（[^）]*）：([^\n]*)")
ANS_MARK = "候选人回答："


def load_rows(path: pathlib.Path) -> tuple[list[dict], int]:
    rows, bad = [], 0
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                bad += 1
    return rows, bad


def safe_pick(seq, q):
    """简单百分位（无 numpy 依赖）。"""
    if not seq:
        return 0
    s = sorted(seq)
    idx = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return s[idx]


def analyze(rows: list[dict], bad_json: int) -> dict:
    n = len(rows)
    directions: Counter = Counter()
    categories: Counter = Counter()
    questions: set[str] = set()
    scores: list[int] = []
    answer_lens: list[int] = []
    user_lens: list[int] = []
    label_lens: list[int] = []
    dup_counter: Counter = Counter()
    answer_dup: Counter = Counter()
    empty_answers = 0
    schema_ok = 0
    label_json_ok = 0
    dims_present = 0
    dims_sum_ok = 0
    followup_present = 0
    score_range_ok = 0

    for r in rows:
        msgs = r.get("messages")
        if not isinstance(msgs, list) or len(msgs) != 3:
            continue
        roles = [m.get("role") for m in msgs if isinstance(m, dict)]
        if roles != ["system", "user", "assistant"]:
            continue
        schema_ok += 1
        user = msgs[1].get("content") or ""
        raw_label = msgs[2].get("content") or ""
        user_lens.append(len(user))
        label_lens.append(len(raw_label))

        meta = r.get("meta") or {}
        d = meta.get("direction_label") or meta.get("direction") or ""
        if not d:
            m = DIR_RE.search(user)
            d = m.group(1) if m else "未知"
        directions[d] += 1
        cat = meta.get("category")
        if not cat:
            m = Q_RE.search(user)
            cat = m.group(0).split("（")[-1].rstrip("）") if m else "未知"
        categories[cat] += 1
        m = Q_RE.search(user)
        if m:
            questions.add(m.group(1).strip())

        answer = user.split(ANS_MARK, 1)[1] if ANS_MARK in user else ""
        answer_lens.append(len(answer))
        if not answer.strip():
            empty_answers += 1
        answer_dup[(m.group(1).strip() if m else user, answer.strip())] += 1

        dup_counter[hashlib.sha256(
            json.dumps(msgs, ensure_ascii=False).encode("utf-8")).hexdigest()] += 1

        try:
            label = json.loads(raw_label)
        except json.JSONDecodeError:
            continue
        if not isinstance(label, dict):
            continue
        label_json_ok += 1
        score = label.get("score")
        if isinstance(score, (int, float)):
            scores.append(int(score))
            if 0 <= score <= 100:
                score_range_ok += 1
        dims = label.get("dimensions")
        if isinstance(dims, dict) and dims:
            dims_present += 1
            if (all(isinstance(v, (int, float)) and 0 <= v <= 20 for v in dims.values())
                    and abs(sum(dims.values()) - (score or 0)) <= 1):
                dims_sum_ok += 1
        if label.get("followup"):
            followup_present += 1

    dup_rows = n - len(dup_counter)
    dup_qa = sum(v - 1 for v in answer_dup.values() if v > 1)
    return {
        "file_rows": n,
        "bad_json_lines": bad_json,
        "schema_ok": schema_ok,
        "schema_ok_rate": round(schema_ok / n, 4) if n else 0,
        "label_json_ok": label_json_ok,
        "label_json_rate": round(label_json_ok / n, 4) if n else 0,
        "questions": len(questions),
        "directions": dict(directions.most_common()),
        "direction_balance": (round(min(directions.values()) / max(directions.values()), 3)
                              if len(directions) > 1 else 1.0),
        "categories": dict(categories.most_common()),
        "score": {
            "avg": round(statistics.mean(scores), 1) if scores else 0,
            "median": round(statistics.median(scores), 1) if scores else 0,
            "p10": safe_pick(scores, 0.10),
            "p90": safe_pick(scores, 0.90),
            "min": min(scores) if scores else 0,
            "max": max(scores) if scores else 0,
            "bins": dict(sorted(Counter(
                f"{min(90, (s // 10) * 10)}-{min(90, (s // 10) * 10) + (9 if s < 90 else 10)}"
                for s in scores).items(), key=lambda kv: int(kv[0].split("-")[0]))),
            "in_range_rate": round(score_range_ok / len(scores), 4) if scores else 0,
            "zero_count": sum(1 for s in scores if s == 0),
        },
        "length_chars": {
            "user_avg": round(statistics.mean(user_lens), 1) if user_lens else 0,
            "user_max": max(user_lens) if user_lens else 0,
            "answer_avg": round(statistics.mean(answer_lens), 1) if answer_lens else 0,
            "answer_median": round(statistics.median(answer_lens), 1) if answer_lens else 0,
            "answer_max": max(answer_lens) if answer_lens else 0,
            "label_avg": round(statistics.mean(label_lens), 1) if label_lens else 0,
        },
        "duplicates": {
            "exact_dup_rows": dup_rows,
            "exact_dup_rate": round(dup_rows / n, 4) if n else 0,
            "unique_rows": len(dup_counter),
            "dup_question_answer_pairs": dup_qa,
        },
        "quality": {
            "empty_answer_rate": round(empty_answers / n, 4) if n else 0,
            "dimensions_rate": round(dims_present / n, 4) if n else 0,
            "dimensions_sum_ok_rate": round(dims_sum_ok / n, 4) if n else 0,
            "followup_rate": round(followup_present / n, 4) if n else 0,
        },
    }


def print_report(name: str, path: pathlib.Path, st: dict) -> None:
    print("=" * 78)
    print(f"[{name}] {path}")
    print("=" * 78)
    print(f"条数: {st['file_rows']} 条（坏行 {st['bad_json_lines']}）；"
          f"schema 合法 {st['schema_ok']} ({st['schema_ok_rate']:.1%})")
    print(f"题目数: {st['questions']}；方向分布: {st['directions']}；"
          f"方向均衡度: {st['direction_balance']}")
    print(f"类别分布: {st['categories']}")
    sc = st["score"]
    print(f"分数: 均值 {sc['avg']} / 中位 {sc['median']} / P10 {sc['p10']} / P90 {sc['p90']}"
          f" / 范围 [{sc['min']}, {sc['max']}] / 0 分 {sc['zero_count']} 条")
    print(f"分数分布: {sc['bins']}")
    ln = st["length_chars"]
    print(f"长度(字符): user 均值 {ln['user_avg']} 最长 {ln['user_max']}；"
          f"回答 均值 {ln['answer_avg']}/中位 {ln['answer_median']}/最长 {ln['answer_max']}；"
          f"标签 均值 {ln['label_avg']}")
    dup = st["duplicates"]
    print(f"重复: 完全重复 {dup['exact_dup_rows']} 条 ({dup['exact_dup_rate']:.2%})；"
          f"唯一 {dup['unique_rows']}；题目+回答重复对 {dup['dup_question_answer_pairs']}")
    q = st["quality"]
    print(f"质量: 空回答 {q['empty_answer_rate']:.2%}；含五维评分 {q['dimensions_rate']:.1%}"
          f"（和=score 一致 {q['dimensions_sum_ok_rate']:.1%}）；追问率 {q['followup_rate']:.1%}")
    print()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="*", default=None,
                    help="要体检的 jsonl 文件（默认真实+合成两个）")
    ap.add_argument("--out", default=str(ROOT / "ml" / "data" / "dataset_health.json"))
    args = ap.parse_args()

    paths = [pathlib.Path(x) if not pathlib.Path(x).is_absolute() else pathlib.Path(x)
             for x in (args.files or [])] or DEFAULT_FILES
    paths = [p if p.is_absolute() else ROOT / p for p in paths]

    report: dict = {"files": {}, "combined": None, "missing_files": []}
    all_rows: list[dict] = []
    for p in paths:
        if not p.exists():
            report["missing_files"].append(str(p))
            print(f"[跳过] 文件不存在: {p}\n")
            continue
        rows, bad = load_rows(p)
        st = analyze(rows, bad)
        report["files"][str(p)] = st
        print_report(p.name, p, st)
        all_rows.extend(rows)

    if all_rows:
        st = analyze(all_rows, 0)
        report["combined"] = st
        print_report("合计", pathlib.Path("(all files)"), st)
    report["generated_at"] = "2026-12-09"
    out = pathlib.Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"体检报告已写入: {out}")


if __name__ == "__main__":
    main()
