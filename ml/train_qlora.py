# -*- coding: utf-8 -*-
"""Qwen2.5-1.5B-Instruct + 4bit QLoRA 训练脚本（目标：12GB 显存的 RTX 5070 Ti Laptop）。

===============================================================================
一、环境准备（只在独立目录 ml/.venv-ml 里装，不污染项目 .venv）
===============================================================================
Windows / NVIDIA 驱动 616.87 / Python 3.12，跑在 E: 盘（剩余空间充足）：

    # 1) 用项目 venv 的 Python 建独立训练 venv
    .venv\\Scripts\\python.exe -m venv ml\\.venv-ml
    set MLPY=ml\\.venv-ml\\Scripts\\python.exe

    # 2) 装 PyTorch（cu128，支持 RTX 50 系 sm_120；约 2~3GB 下载）
    %MLPY% -m pip install --index-url https://download.pytorch.org/whl/cu128 torch

    # 3) 装训练依赖（国内建议清华源，本机 pip 已配好）
    %MLPY% -m pip install transformers peft datasets accelerate bitsandbytes trl

说明：
- trl 仅 ml/train_lora.py 旧骨架使用；本脚本用 transformers.Trainer 自实现，
  不依赖 trl 的版本差异，少踩坑。
- bitsandbytes 在 Windows 上建议 >=0.46（官方提供 Windows wheel）。若安装/加载失败，
  本脚本会自动回退到 bf16 LoRA（1.5B 在 12GB 上完全放得下，7B 不行）。
- 国内访问 HF 用镜像：set HF_ENDPOINT=https://hf-mirror.com（huggingface.co 本机超时）。

===============================================================================
二、显存/可行性（12GB）
===============================================================================
- Qwen2.5-1.5B-Instruct：bf16 权重约 3.1GB；4bit NF4 约 1.1GB。
  QLoRA 训练峰值（seq 2048，bs1，梯度检查点）约 4~6GB，余量充足；
  同样脚本 3B 约 7~8GB 也可跑。
- Qwen2.5-7B-Instruct：4bit 权重约 4.3GB，LoRA + paged_adamw_8bit 约 0.5~1GB，
  激活（bs1、seq 1024、梯度检查点）约 1.5~2.5GB → 峰值 8~10GB，
  **12GB 能跑但很紧**。必须：--max-len 1024、--batch 1、--grad-accum 16、
  paged_adamw_8bit、不开 packing；seq 2048 或 bs2 基本会 OOM。
  训练速度约 1.5B 的 1/4~1/5（笔记本 5070 Ti 预计 1~2s/step，几百条数据可接受）。
- 7B 的 LoRA 合并（merge）需要先把 4bit 权重反量化成 bf16（约 15GB 内存/显存），
  12GB 显存不够，请在 CPU 上 merge（本机 32GB 内存足够）或分片保存。
- 结论：先用 1.5B 打通「数据→训练→合并→部署→平台接入」全链路，再决定是否上 7B。

===============================================================================
三、使用
===============================================================================
    # 冒烟测试（5 步，验证显存/依赖/数据管道）
    %MLPY% ml\\train_qlora.py --smoke

    # 正式训练（1.5B，默认数据：合成 + 真实导出）
    %MLPY% ml\\train_qlora.py --epochs 3 --out ml\\out\\interview-qlora-1.5b

    # 训练完合并 LoRA 成完整 bf16 模型（再转 GGUF/Ollama）
    %MLPY% ml\\train_qlora.py --merge-only --out ml\\out\\interview-qlora-1.5b

    # 7B（显存紧，按这些参数来）
    %MLPY% ml\\train_qlora.py --base Qwen/Qwen2.5-7B-Instruct ^
        --max-len 1024 --batch 1 --grad-accum 16 --epochs 1 --out ml\\out\\interview-qlora-7b

数据格式见 ml/data/README.md；标签 JSON 与 backend/app/services/llm.py 的
grade_answer 返回契约一致（score/dimensions/feedback/followup）。
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_BASE = ROOT / "ml" / "out" / "models" / "Qwen2.5-1.5B-Instruct"
DEFAULT_DATA = [ROOT / "ml" / "data" / "synthetic_sft.jsonl",
                ROOT / "ml" / "data" / "interview_sft.jsonl"]


# ---------------------------------------------------------------------------
# 数据
# ---------------------------------------------------------------------------
def load_rows(paths: list[pathlib.Path], limit: int = 0) -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    for p in paths:
        if not p.exists():
            print(f"[warn] 数据文件不存在，跳过: {p}")
            continue
        with p.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    print(f"[warn] 跳过坏行: {p}")
                    continue
                msgs = r.get("messages")
                if (not isinstance(msgs, list) or len(msgs) != 3
                        or [m.get("role") for m in msgs] != ["system", "user", "assistant"]):
                    print(f"[warn] 跳过 schema 不符样本: {p}")
                    continue
                try:
                    json.loads(msgs[2]["content"])
                except (json.JSONDecodeError, TypeError):
                    print(f"[warn] 跳过标签非 JSON 样本: {p}")
                    continue
                key = json.dumps(msgs, ensure_ascii=False)
                if key in seen:
                    continue
                seen.add(key)
                rows.append(r)
    if limit:
        rows = rows[:limit]
    if not rows:
        raise SystemExit("训练数据为空：先运行 ml/synthetic_data.py 或 ml/export_dataset.py")
    return rows


def _as_ids(enc) -> list[int]:
    """兼容 transformers 4.x（list[int]）与 5.x（BatchEncoding）的返回值。"""
    if isinstance(enc, dict) or hasattr(enc, "input_ids"):
        try:
            return list(enc["input_ids"])
        except (KeyError, TypeError):
            pass
    return list(enc)


def build_examples(tok, rows: list[dict], max_len: int) -> list[dict]:
    """把 messages 转成 input_ids/labels；只对 assistant 部分计算 loss。"""
    examples: list[dict] = []
    skipped = 0
    for r in rows:
        msgs = [{"role": m["role"], "content": m["content"]} for m in r["messages"]]
        try:
            full = _as_ids(tok.apply_chat_template(msgs, tokenize=True))
            prompt = _as_ids(tok.apply_chat_template(msgs[:-1], tokenize=True,
                                                    add_generation_prompt=True))
        except Exception as exc:  # 模板异常时跳过该条
            print(f"[warn] chat template 失败，跳过一条: {exc}")
            skipped += 1
            continue
        labels = [-100] * len(prompt) + list(full[len(prompt):])
        if len(full) > max_len:
            cut = len(full) - max_len
            full = full[cut:]
            labels = labels[cut:]
        if not any(l != -100 for l in labels):
            skipped += 1
            continue
        examples.append({"input_ids": list(full), "labels": labels})
    if skipped:
        print(f"[warn] 跳过 {skipped} 条（模板失败/超长截断后无 completion）")
    return examples


class PadCollator:
    def __init__(self, pad_id: int):
        self.pad_id = pad_id

    def __call__(self, feats: list[dict]) -> dict:
        import torch
        max_len = max(len(f["input_ids"]) for f in feats)
        input_ids, labels, attn = [], [], []
        for f in feats:
            pad = max_len - len(f["input_ids"])
            input_ids.append(f["input_ids"] + [self.pad_id] * pad)
            labels.append(f["labels"] + [-100] * pad)
            attn.append([1] * len(f["input_ids"]) + [0] * pad)
        return {"input_ids": torch.tensor(input_ids, dtype=torch.long),
                "labels": torch.tensor(labels, dtype=torch.long),
                "attention_mask": torch.tensor(attn, dtype=torch.long)}


# ---------------------------------------------------------------------------
# 模型
# ---------------------------------------------------------------------------
def load_model(base: str, use_4bit: bool, allow_bf16_fallback: bool, device: str):
    import torch
    from transformers import AutoModelForCausalLM

    kwargs = dict(trust_remote_code=True)
    if device == "cpu":
        print("[info] CPU 模式：强制 bf16 LoRA（仅用于验证训练管道，不用于正式训练）")
        use_4bit = False
    elif use_4bit:
        try:
            import bitsandbytes  # noqa: F401
        except Exception as exc:  # pragma: no cover
            if not allow_bf16_fallback:
                raise SystemExit(
                    f"bitsandbytes 不可用（{exc}）。可加 --no-4bit 用 bf16 LoRA，"
                    "或按脚本头部说明安装 bitsandbytes>=0.46")
            print(f"[warn] bitsandbytes 不可用（{exc}），回退 bf16 LoRA（1.5B 显存够用）")
            use_4bit = False

    dtype = torch.float32 if device == "cpu" else torch.bfloat16
    device_map = {"": "cpu"} if device == "cpu" else {"": 0}
    if use_4bit:
        from transformers import BitsAndBytesConfig
        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16)
        print("[info] 4bit NF4 QLoRA 模式")
    else:
        print(f"[info] {'fp32' if device == 'cpu' else 'bf16'} LoRA 模式（未量化）")

    # transformers 5.x 默认启用 kernels（会尝试从 HF 下载 rotary kernel，离线/国内网络下必挂）
    # 这里显式关闭并兼容旧版本不认该参数的情况。
    def _load(dtype_key: str, extra: dict):
        return AutoModelForCausalLM.from_pretrained(
            base, **{dtype_key: dtype}, device_map=device_map, **kwargs, **extra)

    last_err: Exception | None = None
    model = None
    for dtype_key in ("dtype", "torch_dtype"):
        for extra in ({"use_kernels": False}, {}):
            try:
                model = _load(dtype_key, extra)
                break
            except TypeError as exc:
                last_err = exc
                continue
            except ValueError as exc:
                if "kernels" in str(exc).lower():
                    last_err = exc
                    continue
                raise
        if model is not None:
            break
    if model is None:
        raise last_err or RuntimeError("模型加载失败")
    return model, use_4bit


def attach_lora(model, use_4bit: bool):
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

    if use_4bit:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model.gradient_checkpointing_enable()
    if hasattr(model, "config"):
        model.config.use_cache = False
    lora = LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
        task_type="CAUSAL_LM",
        # Qwen2.5 全部线性层；等价于 all-linear
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"])
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()
    return model


def make_trainer(model, tok, examples, args):
    from transformers import Trainer, TrainingArguments

    try:
        from datasets import Dataset
        train_ds = Dataset.from_list(examples)
    except Exception:  # datasets 不可用时用最小包装
        class ListDataset:
            def __init__(self, data):
                self.data = data

            def __len__(self):
                return len(self.data)

            def __getitem__(self, i):
                return self.data[i]

        train_ds = ListDataset(examples)

    steps_per_epoch = max(1, len(examples) // max(1, args.batch * args.grad_accum))
    total_steps = (args.max_steps if args.max_steps and args.max_steps > 0
                   else max(1, int(steps_per_epoch * args.epochs)))
    warmup_steps = max(1, int(total_steps * 0.03))

    common = dict(
        output_dir=str(args.out),
        per_device_train_batch_size=args.batch,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        num_train_epochs=args.epochs,
        logging_steps=args.logging_steps,
        save_steps=args.save_steps,
        save_total_limit=2,
        save_strategy="steps",
        bf16=args.device == "cuda",
        use_cpu=args.device == "cpu",
        optim="paged_adamw_8bit" if args.use_4bit else "adamw_torch",
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        report_to="none",
        remove_unused_columns=False,
        dataloader_num_workers=0,
        seed=args.seed,
        warmup_steps=warmup_steps,
        lr_scheduler_type="cosine",
        logging_first_step=True,
    )
    if args.max_steps and args.max_steps > 0:
        common["max_steps"] = args.max_steps
    targs = TrainingArguments(**common)
    kw = dict(model=model, args=targs, train_dataset=train_ds,
              data_collator=PadCollator(tok.pad_token_id or tok.eos_token_id))
    try:
        return Trainer(processing_class=tok, **kw)
    except TypeError:  # 老版本 transformers
        return Trainer(tokenizer=tok, **kw)


def gpu_peak_gb() -> float:
    try:
        import torch
        if torch.cuda.is_available():
            return round(torch.cuda.max_memory_allocated() / (1024 ** 3), 2)
    except Exception:
        pass
    return 0.0


def generate_sample(model, tok, examples: list[dict], device: str = "cuda",
                    max_new: int = 96) -> str:
    import torch
    ex = examples[0]
    dev = "cuda" if device == "cuda" else "cpu"
    ids = torch.tensor([ex["input_ids"]], device=dev)
    with torch.no_grad():
        out = model.generate(ids, max_new_tokens=max_new, do_sample=False,
                             temperature=None, top_p=None,
                             pad_token_id=tok.pad_token_id or tok.eos_token_id)
    return tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Qwen2.5 4bit QLoRA 面试模型训练")
    ap.add_argument("--base", default=str(DEFAULT_BASE),
                    help="基座：本地目录（默认 ml/out/models/Qwen2.5-1.5B-Instruct）"
                         "或 HF 名称，如 Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--data", nargs="*", default=None,
                    help="训练 jsonl，默认 合成 + 真实导出")
    ap.add_argument("--out", default=str(ROOT / "ml" / "out" / "interview-qlora-1.5b"))
    ap.add_argument("--epochs", type=float, default=3.0)
    ap.add_argument("--max-steps", type=int, default=-1)
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--max-len", type=int, default=1024)
    ap.add_argument("--limit", type=int, default=0, help="只用前 N 条（调试用）")
    ap.add_argument("--no-4bit", action="store_true", help="不用 4bit，跑 bf16 LoRA")
    ap.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto",
                    help="auto：有 CUDA 用 GPU，否则 CPU（CPU 仅用于验证管道）")
    ap.add_argument("--no-bf16-fallback", action="store_true",
                    help="bitsandbytes 不可用时直接报错，不回退")
    ap.add_argument("--smoke", action="store_true",
                    help="冒烟测试：limit=64、5 步、打印生成样例")
    ap.add_argument("--sample-gen", action="store_true", help="训练后生成一条样例")
    ap.add_argument("--merge", action="store_true", help="训练后合并 LoRA 并保存 bf16 模型")
    ap.add_argument("--merge-only", action="store_true",
                    help="不训练，加载 --out 里的 LoRA 合并成 bf16 模型（CPU 上做，适合 7B）")
    ap.add_argument("--merged-dir", default="", help="合并后的输出目录")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--logging-steps", type=int, default=5)
    ap.add_argument("--save-steps", type=int, default=100)
    args = ap.parse_args()

    base = str(args.base)
    if not pathlib.Path(base).exists() and "Qwen" in base:
        os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
        print(f"[info] 本地不存在，尝试从 HF 镜像下载基座: {base}")

    if args.smoke:
        args.limit = args.limit or 64
        args.max_steps = args.max_steps if args.max_steps > 0 else 5
        args.logging_steps = 1
        args.save_steps = 999999
        args.sample_gen = True
        print("[smoke] limit=64 max_steps=5 sample_gen=on")

    paths = [pathlib.Path(x) if pathlib.Path(x).is_absolute() else ROOT / x
             for x in (args.data or DEFAULT_DATA)]
    rows = load_rows(paths, args.limit)
    print(f"[data] 样本 {len(rows)} 条，来源 {[str(p) for p in paths]}")

    import torch
    if args.device == "auto":
        args.device = "cuda" if torch.cuda.is_available() else "cpu"
    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("指定了 --device cuda，但 CUDA 不可用：检查 NVIDIA 驱动 / "
                         "是否装了 cu128 版 torch（pip show torch 看版本号带 +cu128）")
    if args.device == "cuda":
        print(f"[env] torch {torch.__version__} | cuda {torch.version.cuda} | "
              f"GPU {torch.cuda.get_device_name(0)} | "
              f"显存 {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GiB")
    else:
        print(f"[env] torch {torch.__version__} | CPU 模式（验证管道用，正式训练请用 GPU）")

    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    if tok.chat_template is None:
        raise SystemExit("tokenizer 没有 chat_template，请确认基座是 Instruct 版本且文件完整")

    merged_dir = pathlib.Path(args.merged_dir or str(args.out) + "-merged")
    if args.merge_only:
        print(f"[merge] 从 {args.out} 加载 LoRA，在 CPU 上合并 → {merged_dir}")
        base_model = AutoModelForCausalLM.from_pretrained(
            base, torch_dtype=torch.bfloat16, device_map="cpu", trust_remote_code=True)
        model = PeftModel.from_pretrained(base_model, str(args.out))
        merged = model.merge_and_unload()
        merged_dir.mkdir(parents=True, exist_ok=True)
        merged.save_pretrained(str(merged_dir), safe_serialization=True)
        tok.save_pretrained(str(merged_dir))
        print(f"[merge] 已保存: {merged_dir}")
        return

    examples = build_examples(tok, rows, args.max_len)
    print(f"[data] tokenize 完成 {len(examples)} 条（max_len={args.max_len}）")
    if not examples:
        raise SystemExit("tokenize 后无有效样本")

    model, args.use_4bit = load_model(base, not args.no_4bit,
                                      not args.no_bf16_fallback, args.device)
    model = attach_lora(model, args.use_4bit)
    trainer = make_trainer(model, tok, examples, args)

    t0 = time.time()
    trainer.train()
    elapsed = time.time() - t0
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    trainer.save_model(str(out))
    tok.save_pretrained(str(out))
    peak = gpu_peak_gb()
    print(f"[done] 训练完成 {elapsed:.1f}s | 显存峰值 {peak} GiB | LoRA 已存: {out}")

    if args.sample_gen:
        try:
            text = generate_sample(model, tok, examples, args.device,
                                   max_new=48 if args.device == "cpu" else 96)
            print("[sample] 模型输出（未训练充分，仅验证推理链路）：")
            print(text[:600])
        except Exception as exc:  # 生成失败不影响训练结论
            print(f"[warn] 样例生成失败: {exc}")

    if args.merge:
        print("[merge] 合并 LoRA（7B 建议改用 --merge-only 在 CPU 上做）")
        merged = model.merge_and_unload()
        merged_dir.mkdir(parents=True, exist_ok=True)
        merged.save_pretrained(str(merged_dir), safe_serialization=True)
        tok.save_pretrained(str(merged_dir))
        print(f"[merge] 已保存: {merged_dir}")

    print("\n下一步：")
    print(f"  1) 合并：{sys.executable} ml/train_qlora.py --merge-only --out {out} --base {base}")
    print("  2) 转 GGUF（llama.cpp）或直接加载 merged 目录起 OpenAI 兼容服务（见 ml/README.md）")
    print("  3) 平台配置 INTERVIEW_LLM_BASE / INTERVIEW_LLM_MODEL")


if __name__ == "__main__":
    main()
