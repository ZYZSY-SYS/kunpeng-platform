"""代码沙盒：任务清单、提交（写入能力证据）与 AI 双模式（答案 / 引导）。"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .deps import current_user, get_db
from ..models.models import Competency, Evidence, User
from ..seeddata import SANDBOX_TASKS

router = APIRouter(prefix="/api/sandbox", tags=["代码沙盒"])

TASK_MAP = {t["id"]: t for t in SANDBOX_TASKS}
# 危险调用拦截：当前 Python 代码在服务器子进程里跑，不是容器，先做静态限制
FORBIDDEN = ("open(", "eval(", "exec(", "__import__", "import os", "import sys,", "import socket",
             "import subprocess", "import shutil", "import pathlib", "import requests",
             "import urllib", "import importlib", "os.system", "os.popen", "os.remove",
             "os.listdir", "subprocess.", "socket.", "shutil.", "__", "getattr", "globals(", "locals(", "vars(", "ctypes", "breakpoint", "import pty", "fcntl")


def _unsafe(code: str) -> str | None:
    low = (code or "").lower()
    for bad in FORBIDDEN:
        if bad in low:
            return bad
    return None


def _public(t: dict) -> dict:
    return {k: t[k] for k in ("id", "title", "lang", "level", "desc", "starter")}


@router.get("/tasks")
def list_tasks():
    return {"items": [_public(t) for t in SANDBOX_TASKS]}


@router.get("/tasks/{task_id}")
def get_task(task_id: str):
    t = TASK_MAP.get(task_id)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    return {**_public(t), "fn": t["fn"], "tests": t["tests"]}


class SubmitIn(BaseModel):
    task_id: str
    code: str = Field(default="", max_length=20000)
    passed: int = 0
    total: int = 0


@router.post("/submit")
def submit(body: SubmitIn, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    t = TASK_MAP.get(body.task_id)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    total = max(1, body.total or len(t["tests"]))
    passed = max(0, min(total, body.passed))
    score = round(100 * passed / total)
    created = False
    if score >= 60:
        comp = db.scalar(select(Competency).where(Competency.code == t["comp"]))
        if comp:
            idx = [x["id"] for x in SANDBOX_TASKS].index(t["id"])
            exists = db.scalar(select(Evidence).where(
                Evidence.user_id == user.id,
                Evidence.competency_id == comp.id,
                Evidence.source_type == "sandbox",
                Evidence.source_id == 1000 + idx))
            if not exists:
                db.add(Evidence(user_id=user.id, competency_id=comp.id,
                                source_type="sandbox", source_id=1000 + idx,
                                weight=15, note=f"沙盒任务：{t['title']}（{passed}/{total}）"))
                db.commit()
                created = True
    return {"ok": True, "score": score, "passed": passed, "total": total,
            "evidence_created": created,
            "note": "通过后会写入能力证据" if score >= 60 else "正确率不足 60%，未计入证据"}


class AiIn(BaseModel):
    task_id: str
    code: str = Field(default="", max_length=20000)
    mode: str = Field(default="guide", pattern="^(answer|guide)$")
    passed: int = 0
    total: int = 0


@router.post("/ai")
def ai(body: AiIn):
    t = TASK_MAP.get(body.task_id)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    total = max(1, body.total or len(t["tests"]))
    passed = max(0, min(total, body.passed))
    if body.mode == "answer":
        return {"mode": "answer", "title": "参考答案",
                "answer": t["solution"], "explain": t["explain"],
                "note": "答案是学习材料，建议先自己写一版再对照，理解后重写一遍。"}

    code = body.code or ""
    issues: list[str] = []
    hints: list[str] = []
    if code.strip() == t["starter"].strip():
        issues.append("函数体还是空的，先把最小实现补上。")
    if "return" not in code:
        issues.append("没有看到 return：测试拿到的是 undefined。")
    if passed < total:
        issues.append(f"当前 {passed}/{total} 个用例通过，还有 {total - passed} 个失败。")
    if t["id"] == "SB-1" and "for" not in code:
        hints.append("遍历字符串可以用 for...of，逐字符累计。")
    if t["id"] == "SB-1" and "{" not in code:
        hints.append("用一个对象 {} 存每个字符的计数。")
    if t["id"] == "SB-2" and "Set" not in code:
        hints.append("Set 很适合判断“这个值出现过没有”。")
    if t["id"] == "SB-3" and "sort" not in code:
        hints.append("先按区间起点排序，再逐个合并。")
    if t["id"] == "SB-3" and "Math.max" not in code:
        hints.append("合并时右端点取两者的最大值，不要写死。")
    if not hints:
        hints.append("结构基本正确，补齐边界用例（空输入、重复元素）再跑一遍。")
    advice = "先按“问题”改一版再运行；想直接对照实现，可以切到「直接看答案」。"
    return {"mode": "guide", "title": "检查代码与思路",
            "issues": issues, "hints": hints, "advice": advice,
            "note": "当前为规则检查；接入大模型 API 后可给出逐行级修改建议。"}


class RunIn(BaseModel):
    task_id: str
    code: str = Field(default="", max_length=20000)


@router.post("/run")
def run(body: RunIn, user: User = Depends(current_user)):
    t = TASK_MAP.get(body.task_id)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "任务不存在")
    lang = t["lang"]
    if lang == "js":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "JavaScript 在浏览器执行")
    if lang != "python":
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"{lang} 需要容器执行环境，当前未配置")
    bad = _unsafe(body.code)
    if bad:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"代码包含受限调用「{bad.strip()}」。沙盒只允许基础语法与标准输入输出，禁止文件、网络和系统调用。")
    results = []
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "main.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(body.code or "")
        for case in t.get("tests", []):
            try:
                r = subprocess.run([sys.executable, "-I", path],
                                   input=case.get("stdin", ""), text=True,
                                   capture_output=True, timeout=4, cwd=td)
                got = (r.stdout or "").strip()
                expect = (case.get("expect") or "").strip()
                results.append({"ok": got == expect, "got": got,
                                "error": (r.stderr or "").strip()[:300]})
            except subprocess.TimeoutExpired:
                results.append({"ok": False, "error": "运行超时（4 秒）"})
    passed = sum(1 for x in results if x["ok"])
    return {"results": results, "passed": passed, "total": len(results)}
