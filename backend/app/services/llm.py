# -*- coding: utf-8 -*-
"""面试模型接入层：OpenAI 兼容接口（DeepSeek / vLLM / Ollama 均可）。

配置环境变量：
    INTERVIEW_LLM_BASE   例如 http://127.0.0.1:11434/v1 或 https://api.deepseek.com/v1
    INTERVIEW_LLM_MODEL  模型名，例如 interview-qwen2.5-7b / deepseek-chat
    INTERVIEW_LLM_KEY    可选，云端 API Key

未配置时 enabled() 为 False，平台自动回退到规则引擎。
"""
from __future__ import annotations

import json
import os
import urllib.request


def config() -> dict:
    return {
        "base": (os.getenv("INTERVIEW_LLM_BASE") or "").rstrip("/"),
        "model": os.getenv("INTERVIEW_LLM_MODEL") or "",
        "key": os.getenv("INTERVIEW_LLM_KEY") or "",
    }


def enabled() -> bool:
    c = config()
    return bool(c["base"] and c["model"])


def status() -> dict:
    c = config()
    return {"enabled": enabled(), "base": c["base"], "model": c["model"],
            "provider": "openai-compatible"}


def chat(messages: list[dict], temperature: float = 0.3, max_tokens: int = 800,
         timeout: int = 30) -> str:
    c = config()
    if not enabled():
        raise RuntimeError("面试模型未配置（INTERVIEW_LLM_BASE / INTERVIEW_LLM_MODEL）")
    body = json.dumps({"model": c["model"], "messages": messages,
                       "temperature": temperature, "max_tokens": max_tokens}).encode("utf-8")
    req = urllib.request.Request(c["base"] + "/chat/completions", data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    if c["key"]:
        req.add_header("Authorization", "Bearer " + c["key"])
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def _json_reply(prompt: str) -> dict:
    raw = chat([{"role": "system", "content": "只输出 JSON，不要解释。"},
                {"role": "user", "content": prompt}])
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        raw = raw[start:end + 1]
    return json.loads(raw)


def grade_answer(question: str, answer: str, points: list[str], direction: str = "") -> dict:
    """调用模型评分；失败抛异常，由调用方回退规则评分。"""
    prompt = (
        f"方向：{direction or '综合'}\n面试题：{question}\n评分要点：{points}\n"
        f"候选人回答：{answer}\n"
        "按 accuracy/depth/structure/match/evidence 五个维度各 0-20 打分，"
        "输出 JSON：{\"score\":0-100,\"dimensions\":{...},\"feedback\":\"...\",\"followup\":\"可选追问\"}"
    )
    data = _json_reply(prompt)
    data.setdefault("score", 0)
    data.setdefault("feedback", "")
    return data


def generate_report(turns: list[dict], job: str = "") -> dict:
    prompt = (
        f"岗位：{job or '通用'}\n面试记录：{json.dumps(turns, ensure_ascii=False)}\n"
        "输出 JSON 面试报告：{\"summary\":\"\",\"dimensions\":{...},"
        "\"highlights\":[],\"risks\":[],\"decision\":\"建议通过|待定|不通过\",\"next_steps\":[]}"
    )
    return _json_reply(prompt)
