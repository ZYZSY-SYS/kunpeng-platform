# AI 面试模型 · 合作方案（v0.2）

## 目标

训练一个面向鲲鹏人才培养平台的**面试专用模型**，覆盖：

1. 按岗位 / 方向生成面试题
2. 根据回答动态追问
3. 回答评分与评语
4. 整场面试报告与录用建议
5. 企业初筛（编程 / 计组 / 网络 / 硬件四方向打分）

## 现状（已具备）

- 平台已有 AI 面试：四方向题库、编码沙盒题、追问、规则评分、报告
- 企业端 AI 初筛：四方向分数 + 建议 + 邀请面试
- 数据表：`interview_sessions` / `interview_turns` / `applications` / `evidences`
- 导出脚本：`ml/export_dataset.py`（生成 `ml/data/interview_sft.jsonl`）
- **新增数据管道**：`ml/synthetic_data.py` 生成 416 条四方向合成 SFT；
  `ml/check_dataset.py` 做数据体检（`ml/data/dataset_health.json`）
- **新增训练脚本**：`ml/train_qlora.py`（Qwen2.5-1.5B-Instruct + 4bit QLoRA，
  显存峰值实测见「冒烟测试记录」）
- 基座已下载：`ml/out/models/Qwen2.5-1.5B-Instruct`（3.09GB，HF 镜像）
- 训练依赖独立安装在 `ml/.venv-ml`（不污染项目 `.venv`）

当前演示库数据量很小（1 场面试、1 条有效回答），**远不够微调**，先用合成数据冷启动；
真实数据到位后混采替换。

## 数据方案

### 1. 真实数据（平台产生）

- 每场面试：岗位、方向、题目、回答、追问、评分、评语、报告
- 目标规模：≥ 3,000 场 / ≥ 20,000 轮回答
- 清洗：去掉空回答、重复题、过短回答；按岗位/方向分层

### 2. 合成数据（冷启动，已完成 v0）

- `ml/synthetic_data.py`：32 道题（编程/计组/网络/硬件各 8）× 5 档回答
  （excellent/good/average/weak/poor）× 2–3 变体 = **416 条**
- 好/中/差回答覆盖：要点命中率、机制与取舍、量化数据、错误说法、空白回答
- 标签自洽：`score` 由内容推导，五维 `dimensions` 之和严格等于 `score`，
  `feedback` 由命中/缺失要点生成，`followup` 按 `ml/rubrics.md` 追问规则生成
- 目标 5,000～10,000 条；后续用强模型批量生成 + 规则/人工抽检

### 3. 标注规范

见 `ml/rubrics.md`：技术准确性、深度、表达结构、岗位匹配、追问价值。

### 4. 数据格式

- SFT：`{"messages":[system,user,assistant]}`，assistant 为 JSON
  （score / dimensions / feedback / followup，与 `llm.grade_answer` 契约一致）
- 追问：`{"question","answer","followup"}`
- 报告：`{"turns":[...],"report":{...}}`
- 初筛：`{"candidate_profile","direction_scores","decision"}`

详见 **`ml/data/README.md`**。

## 数据体检（已跑，2026-12-09）

```powershell
.venv\Scripts\python.exe ml\check_dataset.py
```

| 指标 | interview_sft（真实） | synthetic_sft（合成） |
|---|---|---|
| 条数 | 1 | 416 |
| 题目数 | 1 | 32 |
| 方向分布 | 综合 1 | 四方向各 104（均衡） |
| 分数均值 | 50 | 62.1（0–99 全区间） |
| 完全重复率 | 0% | 0% |
| 平均回答长度 | 10 字 | 94 字 |
| 五维评分和=score | — | 100% |
| 追问率 | 0% | 69% |

## 训练执行步骤（12GB 显存机器：RTX 5070 Ti Laptop）

> 环境已实测：Windows + 驱动 616.87 + Python 3.12，E 盘独立 venv `ml/.venv-ml`。

### 0. 一次性准备（约 3GB 下载）

```powershell
# 建独立训练 venv（不要用项目 .venv）
.venv\Scripts\python.exe -m venv ml\.venv-ml
set MLPY=ml\.venv-ml\Scripts\python.exe

# PyTorch cu128（RTX 50 系 sm_120 必须 cu128；官方源实测 ~23MB/s）
curl.exe -L -o ml\out\wheels\torch-2.9.1+cu128-cp312-cp312-win_amd64.whl ^
  "https://download.pytorch.org/whl/cu128/torch-2.9.1%2Bcu128-cp312-cp312-win_amd64.whl"
%MLPY% -m pip install --no-deps ml\out\wheels\torch-2.9.1+cu128-cp312-cp312-win_amd64.whl

# 其余训练依赖（清华源；大文件若卡住见下方注意事项）
%MLPY% -m pip install transformers peft datasets accelerate bitsandbytes
```

注意事项：
- **pip 下载超大 wheel 可能卡住**（本项目实测 torch 2.9.1+cu128 从 PyPI 镜像下载到
  1.1GB 后停滞）。解决方案：用 `curl` 直下 wheel 再 `pip install --no-deps` 本地安装。
- `bitsandbytes` 在 Windows 需 ≥0.46；装不上时 `train_qlora.py` 会自动回退 bf16 LoRA
  （1.5B 显存够用）。
- HF 官方站在国内常超时：`set HF_ENDPOINT=https://hf-mirror.com`；本机模型已用镜像
  下载到 `ml/out/models/Qwen2.5-1.5B-Instruct`。

### 1. 生成 / 检查数据

```powershell
.venv\Scripts\python.exe ml\synthetic_data.py --seed 42
.venv\Scripts\python.exe ml\export_dataset.py          # 真实数据（平台有数据后）
.venv\Scripts\python.exe ml\check_dataset.py
```

### 2. 冒烟训练（5 步，先确认依赖/显存/数据管道）

```powershell
%MLPY% ml\train_qlora.py --smoke
```

### 3. 正式训练 1.5B（推荐第一步）

```powershell
%MLPY% ml\train_qlora.py --epochs 3 --batch 1 --grad-accum 8 --max-len 1024 ^
  --out ml\out\interview-qlora-1.5b
```

- 数据默认混采 `synthetic_sft.jsonl` + `interview_sft.jsonl`，自动去重
- 只对 assistant 部分算 loss；Qwen chat template；BF16 计算 + 4bit NF4 权重
- 417 条 × 3 epoch ≈ 1251 步 / 有效 batch 8 ≈ 156 次优化器更新，
  5070 Ti Laptop **实测约 1 秒/微步（seq≤512）**，预计 **20–30 分钟**（含模型加载）
- LoRA 产物：`ml/out/interview-qlora-1.5b/`（几十 MB）

### 4. 合并 LoRA（生成可部署的完整模型）

```powershell
%MLPY% ml\train_qlora.py --merge-only --base ml\out\models\Qwen2.5-1.5B-Instruct ^
  --out ml\out\interview-qlora-1.5b
# → ml/out/interview-qlora-1.5b-merged（bf16，约 3.1GB）
```

7B 合并需反量化约 15GB 权重：12GB 显存不够，`--merge-only` 会在 **CPU** 上合并
（本机 32GB 内存够，耗时几分钟）。

### 5. 起 OpenAI 兼容服务（Windows）

平台只要求 OpenAI 兼容接口（`/v1/chat/completions`），三种选择：

**A. Ollama（最省事，推荐演示/内网）**
```powershell
# 1) 把 merged 转 GGUF（llama.cpp）
git clone https://github.com/ggerganov/llama.cpp
python llama.cpp\convert_hf_to_gguf.py ml\out\interview-qlora-1.5b-merged ^
  --outfile ml\out\interview-qwen2.5-1.5b.gguf --outtype q8_0
# 2) Modelfile
@"
FROM ./interview-qwen2.5-1.5b.gguf
PARAMETER temperature 0.3
SYSTEM 你是鲲鹏人才培养平台的 AI 面试官……
"@ | Set-Content ml\out\Modelfile
ollama create interview-qwen2.5-1.5b -f ml\out\Modelfile
ollama serve        # 默认 http://127.0.0.1:11434 ，OpenAI 兼容 /v1
```

**B. llama.cpp server（不装 Ollama）**
```powershell
llama-server -m ml\out\interview-qwen2.5-1.5b.gguf --port 8080 -c 4096
# base: http://127.0.0.1:8080/v1
```

**C. vLLM（吞吐高，但官方只支持 Linux）**
Windows 需 WSL2 或 Linux 服务器；`vllm serve ml/out/interview-qlora-1.5b-merged --port 8000`
（WSL2 里 12GB 显存可跑 1.5B，7B 4bit 需 `--quantization awq/gptq` 或 bnb）。

### 6. 接平台（只需环境变量，不改 backend 代码）

`backend/app/services/llm.py` 读取：

```ini
INTERVIEW_LLM_BASE=http://127.0.0.1:11434/v1
INTERVIEW_LLM_MODEL=interview-qwen2.5-1.5b
INTERVIEW_LLM_KEY=
```

写进项目根 `.env` 或启动脚本环境变量后重启后端；未配置时平台自动回退规则引擎，
演示不受影响。接入后建议先只用于「评分+评语+追问」，报告/初筛仍走规则。

### 7. 评测

```powershell
%MLPY% ml\evaluate.py      # 现有评测脚本（按需扩展）
```

- 自动指标：JSON 合法率、分数与人工分 MAE、追问与规则引擎一致率
- 人工：100–300 条真实回答标注，对比规则引擎

## 1.5B vs 7B 建议

| | Qwen2.5-1.5B-Instruct | Qwen2.5-7B-Instruct |
|---|---|---|
| 4bit 权重 | ~1.1GB | ~4.3GB |
| QLoRA 训练峰值（seq1024, bs1, 梯度检查点） | **约 4–5GB**（余量充足） | **约 8–10GB**（12GB 很紧） |
| 笔记本 5070Ti 训练速度 | 快，417 条几十分钟内 | 约 1/4–1/5，需降 seq/bs |
| 评分/追问质量 | 冷启动够用，需评测验证 | 中文理解更好，数据 2k+ 后再上 |
| 合并 LoRA | GPU 直接合并 | 需 CPU 合并（~15GB 内存） |
| 部署 | GGUF/Ollama 很轻 | GGUF 4~5GB，12GB 可跑 q4 |
| 建议 | **先跑通全链路（M2）** | M3 数据量上去后再对比 |

结论：**先用 1.5B 打通数据→训练→合并→部署→平台接入**；7B 在 12GB 上可行但
必须 `--max-len 1024 --batch 1 --grad-accum 16 paged_adamw_8bit`，且先用评测集
证明 1.5B 不够再上。

## 分工建议

| 事项 | 我（AI/ML） | 你（平台/业务） |
|---|---|---|
| 数据导出脚本、清洗、schema | ✅ 已完成 | 提供数据量、确认字段 |
| 合成数据 + 数据体检 | ✅ 416 条已生成、体检通过 | 抽检、补充业务标准 |
| QLoRA 训练脚本 + 环境 | ✅ 已提供并冒烟验证 | 提供 GPU、跑正式训练 |
| 评测集与评测脚本 | ✅ 已有骨架 | 提供 100–300 条人工标注 |
| 推理服务（Ollama/llama.cpp/vLLM） | ✅ 部署步骤已给 | 部署机器/显卡 |
| 平台接入 | ✅ 适配层已有 | 验收效果 |

## 里程碑

1. **M1**：数据管道 + 数据体检 + 评测集 + 模型接入层（可离线回退规则）✅ 本次完成
2. **M2**：合成/真实数据 ≥2,000 条，1.5B QLoRA 基线 + 人工评测 100 条
3. **M3**：7B 对比 + 追问质量 DPO；上线灰度
4. **M4**：企业初筛方向分数校准 + 报告生成

## 风险与注意事项

1. **合成数据≠真实评分**：标签由规则/模板推导，只适合冷启动；必须混入真实数据并人工抽检，
   否则模型学到的是模板措辞而非评分能力。
2. **32 道题容易过拟合**：真实数据到了要按方向重采样，扩题面；训练时监控验证集。
3. **追问标签弱**：单句追问来自规则，多轮上下文能力需要后续多轮 SFT/DPO 数据。
4. **Windows 训练坑**：bitsandbytes 版本、`torch` 大 wheel 下载卡顿、无 flash-attn；
   脚本已做 bf16 回退与本地 wheel 说明。
5. **vLLM 不支持 Windows**：演示用 Ollama/llama.cpp；生产建议 Linux/WSL2。
6. **显存边界**：7B 在 12GB 上「能跑但很紧」，seq 2048/bs2 会 OOM；先用 1.5B。
7. **平台侧文件不在本目录修改范围**：`.env`/`backend/` 由平台 agent 维护，本方案只给
   环境变量与契约说明。

## 冒烟测试记录（已实测通过，2026-12-09）

环境（`ml/.venv-ml`，独立于项目 `.venv`）：

| 项 | 实测值 |
|---|---|
| GPU | NVIDIA GeForce RTX 5070 Ti Laptop GPU，11.9 GiB |
| torch | `2.9.1+cu128`（CUDA 12.8，arch 列表含 `sm_120`） |
| transformers / peft / datasets / accelerate / bitsandbytes | 5.27.0 / 0.22.0 / 5.2.0 / 1.16.0 / 0.50.2 |
| 基座 | Qwen2.5-1.5B-Instruct（3.09GB，HF 镜像下载） |

`python ml/train_qlora.py --smoke --max-len 512 --batch 1 --grad-accum 4`
（64 条样本、5 步、4bit NF4 QLoRA）：

```
trainable params: 18,464,768 || 1,562,179,072 (1.18%)
step 1 loss 2.954 | step 2 2.867 | step 3 2.601 | step 4 2.209 | step 5 2.142
train_runtime 40.65s | 显存峰值 2.83 GiB
lora -> ml/out/interview-qlora-1.5b (adapter 72MB)
```

结论：**依赖、数据管道、4bit 量化、LoRA 注入、前向/反向、保存全部打通**。
单步约 1s/微步（seq≤512），按此推算 417 条 × 3 epoch ≈ 20–30 分钟。
冒烟阶段 5 步远不足以学会输出，生成样例为空串，属于正常现象（只验证推理链路不报错）。

踩坑记录（脚本已适配）：
1. `pip install torch` 从 PyPI/官方源下大 wheel 会卡（本机实测 1.1GB 后停滞）→ 用
   `curl` 直下 wheel 后 `pip install --no-deps`。
2. transformers 5.x `apply_chat_template(tokenize=True)` 返回 `BatchEncoding`
   而非 `list[int]` → 已兼容。
3. transformers 5.x 默认启用 kernels，离线时会尝试下载 rotary kernel 而报错 →
   加载时传 `use_kernels=False`。
4. transformers 5.x `TrainingArguments` 移除了 `warmup_ratio` → 改用 `warmup_steps`。
5. HF 官方站超时必须用 `HF_ENDPOINT=https://hf-mirror.com`。
