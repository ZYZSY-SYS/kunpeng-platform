"""语音能力：选择 Silero VAD 作为目标模型，提供状态与回退说明。"""
from __future__ import annotations

import importlib.util
import pathlib

from fastapi import APIRouter

router = APIRouter(prefix="/api/voice", tags=["语音"])

MODEL = pathlib.Path(__file__).resolve().parents[3] / "models" / "silero_vad.onnx"


@router.get("/status")
def status():
    has_onnx = importlib.util.find_spec("onnxruntime") is not None
    return {
        "chosen": "silero_vad",
        "model_present": MODEL.exists(),
        "onnxruntime": has_onnx,
        "ready": MODEL.exists() and has_onnx,
        "fallback": "浏览器语音识别 + 本地能量 VAD（无需模型，已启用）",
        "providers": [
            {"id": "silero_vad", "kind": "VAD", "note": "目标方案：断句/静音检测，模型约 2MB，CPU 可跑"},
            {"id": "sensevoice", "kind": "ASR", "note": "中文识别效果好，但模型较大，需 GPU/大内存"},
            {"id": "kokoro", "kind": "TTS", "note": "用于面试官语音播报，需额外音频输出链路"},
        ],
        "install": "pip install onnxruntime，并把 silero_vad.onnx 放到 models/ 目录即可启用",
    }