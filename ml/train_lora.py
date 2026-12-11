# -*- coding: utf-8 -*-
"""面试专用模型 LoRA 微调脚本（需 GPU 与训练依赖，平台默认不执行）。

准备：
    pip install torch transformers peft trl datasets accelerate
数据：
    python ml/export_dataset.py  → ml/data/interview_sft.jsonl
运行：
    python ml/train_lora.py --base Qwen/Qwen2.5-7B-Instruct \
        --data ml/data/interview_sft.jsonl --out ml/out/interview-lora
"""
import argparse
import json
import pathlib


def load_rows(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--data", default="ml/data/interview_sft.jsonl")
    ap.add_argument("--out", default="ml/out/interview-lora")
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--batch", type=int, default=1)
    args = ap.parse_args()

    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import SFTConfig, SFTTrainer

    rows = load_rows(args.data)
    if not rows:
        raise SystemExit("训练数据为空，请先导出/合成数据")
    ds = Dataset.from_list([{"messages": r["messages"]} for r in rows])

    tok = AutoTokenizer.from_pretrained(args.base, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.base, torch_dtype=torch.bfloat16, device_map="auto",
        trust_remote_code=True)

    lora = LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"])

    cfg = SFTConfig(
        output_dir=args.out, num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch,
        gradient_accumulation_steps=8, learning_rate=args.lr,
        logging_steps=10, save_steps=100, bf16=True,
        max_length=2048, packing=False,
        report_to="none")

    trainer = SFTTrainer(model=model, args=cfg, train_dataset=ds,
                         peft_config=lora, processing_class=tok)
    trainer.train()
    trainer.save_model(args.out)
    tok.save_pretrained(args.out)
    print("saved", pathlib.Path(args.out))


if __name__ == "__main__":
    main()
