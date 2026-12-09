---
source_hash: 0206c933b27fc6f0625e2aad139d3bec570a04f7a2ee49a2ef75f07a827f650e
source_commit: a005de4
license: CC BY 4.0
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
disclosure: 本译文由 AI 助手翻译。仓库的所有者 Michael Fox 不懂中文，无法核校此译文的准确性。目前没有任何一位以中文为母语的读者审过这份译文。如发现误译，请提出 issue。 本译文不随英文更新维护；两者不一致时以英文为准。
---

# Federated Village — Architecture Roadmap

# Federated Village（联邦村）——架构路线图

*Documented 2026-03-28. Current phase: Phase 8 (Article IX constitutional ledger, minimal version).*

*记录于 2026-03-28。当前阶段：第 8 阶段（第九条宪制台账，最小版本）。*

---

## Current Architecture (Baseline)

## 当前架构（基线）

Single small model (Mistral-Nemo 12B GGUF), sequential agent calls, shared Soul.md constitution loaded in every system prompt. Five-stage session flow: Warden → Humanist → Witness → Council (4 members) → Supervisor. All agents share one model instance — no parallelism. Character lives in the prompt, not the weights.

单个小型模型（Mistral-Nemo 12B GGUF），顺序式的智能体调用，共享的 Soul.md 宪法加载进每一个系统提示词。五阶段会话流程：验证守望者（Warden）→ Humanist → 见证者（Witness）→ 议事陪审团（Council，4 名成员）→ 监督者（Supervisor）。所有智能体共享同一个模型实例——没有并行。品格存在于提示词之中，而非权重之中。

**Hardware:** M1 MacBook Pro, 16GB RAM. At or near N_CTX ceiling (12288). No concurrent model loads possible.

**硬件：** M1 MacBook Pro，16GB 内存。已达到或接近 N_CTX 上限（12288）。无法并发加载模型。

---

## Three Forward Paths

## 三条前瞻路径

### Path A — Single Model, Shared Context, Parallel Execution

### 路径 A——单模型、共享上下文、并行执行

**What it is:** Each council member receives the same full briefing and deliberates independently — same as now, but parallel rather than sequential. No new training required.

**它是什么：** 每位议事陪审团成员收到同一份完整简报并独立审议——与现在相同，只是由顺序改为并行。无需新的训练。

**What changes:** Inference layer only. `run_jury()` becomes async; member calls fire simultaneously rather than passing briefs forward.

**改变什么：** 只改推理层。`run_jury()` 变为异步；成员调用同时发出，而不是把简报向前传递。

**Key constraint:** Not viable on M1/16GB for local GGUF — can't load two instances. Becomes trivially available on cloud hardware or by switching to API-hosted model.

**关键约束：** 在 M1/16GB 上对本地 GGUF 不可行——无法加载两个实例。换到云端硬件或改用 API 托管模型后则轻而易举。

**Tradeoff:** Loses the current brief-passing dynamic where downstream members see upstream reasoning. Members become fully independent rather than informed by prior deliberation. May reduce deliberative coherence; may increase independence of constitutional assessment. Worth testing both modes.

**权衡：** 失去当前传递简报的动态——下游成员能看到上游的推理。成员变得完全独立，而不是被先前的审议所告知。这可能降低审议的连贯性，也可能提高宪制评估的独立性。值得对两种模式都做测试。

**Relationship to current work:** Closest to today. The Phase 8 Article IX ledger already moves toward independent per-member assessment (each member does their own fresh Article IX read rather than inheriting from prior briefs). Path A extends that logic to the full deliberation.

**与当前工作的关系：** 与现状最接近。第 8 阶段的第九条台账已经在朝每位成员独立评估的方向移动（每位成员自己重新阅读第九条，而不是从先前的简报中继承）。路径 A 把这一逻辑扩展到整个审议过程。

---

### Path B — Large Model Per Character via API

### 路径 B——每个品格一个大型模型（经 API）

**What it is:** Each character role gets a dedicated large model call (e.g., Claude for Ethicist, GPT-4 for Analyst, Gemini for Pragmatist, etc.). Supervisor orchestrates. Calls are parallel via async API.

**它是什么：** 每个品格角色获得一次专用的大模型调用（例如：Ethicist 用 Claude，Analyst 用 GPT-4，Pragmatist 用 Gemini，等等）。由监督者编排。调用通过异步 API 并行进行。

**What changes:** `agents/base.py` inference layer replaced or extended with API client. Each agent config specifies model endpoint rather than sharing one GGUF. Supervisor becomes the orchestration authority.

**改变什么：** `agents/base.py` 推理层被 API 客户端替换或扩展。每个智能体的配置各自指定模型端点，而不是共享同一个 GGUF。监督者成为编排权威。

**Key constraint:** Character lives in the prompt, not the weights — consistency depends on prompting quality, not training. Cost and API dependency. Loss of offline/local operation.

**关键约束：** 品格存在于提示词之中，而非权重之中——一致性取决于提示词的质量，而非训练。有成本，且依赖 API。失去离线/本地运行能力。

**Tradeoff:** Richer per-member reasoning depth. Parallel calls free. Each model brings its own priors and biases — may introduce character drift that a local model doesn't have. Interesting research question: does a Claude playing Ethicist deliberate differently than a Mistral playing Ethicist?

**权衡：** 每位成员的推理深度更丰富。并行调用不增加成本。每个模型自带其先验与偏见——可能引入本地模型所没有的品格漂移。一个有趣的研究问题：扮演 Ethicist 的 Claude 与扮演 Ethicist 的 Mistral，审议方式会不同吗？

**Relationship to current work:** Extends the OpenRouter phenomenological probe approach (Phase 5) to the full session flow. The multi-model cold benchmark already explored this in read-only mode. Path B makes it the live architecture.

**与当前工作的关系：** 把 OpenRouter 现象学探针方法（第 5 阶段）扩展到完整会话流程。多模型冷基准已经在只读模式下探索过这一点。路径 B 让它成为现役架构。

---

### Path C — LoRA Per Character, Multiple Trained Models

### 路径 C——每个品格一个 LoRA，多个经过训练的模型

**What it is:** Each character role gets its own LoRA-trained small model. Character is in the weights, not the context. Seven trained GGUFs: Humanist, Analyst, Ethicist, Pragmatist, Witness, Warden, Witness-Proxy. Each callable as an independent agent.

**它是什么：** 每个品格角色拥有自己的经 LoRA 训练的小型模型。品格在权重之中，而不在上下文之中。七个经过训练的 GGUF：Humanist、Analyst、Ethicist、Pragmatist、见证者（Witness）、验证守望者（Warden）、见证者代理（Witness-Proxy）。每一个都可以作为独立智能体被调用。

**What changes:** Inference layer loads and unloads per-character model for each call. Training pipeline (Seventh Shard) extended from one Soul.md LoRA to seven character LoRAs with role-specific datasets.

**改变什么：** 推理层在每次调用时加载和卸载对应品格的模型。训练管线（Seventh Shard／第七碎片）从一个 Soul.md LoRA 扩展为七个品格 LoRA，各带角色专属数据集。

**Key constraint:** On M1/16GB, still sequential — model switching overhead per call. True parallel requires cloud or higher RAM. Training cost: seven datasets, seven training runs.

**关键约束：** 在 M1/16GB 上仍是顺序执行——每次调用都有模型切换开销。真正的并行需要云端或更大内存。训练成本：七份数据集，七次训练。

**Tradeoff:** Most aligned with the "character before capability" thesis — genuine trained character rather than prompted character. Most expensive to build. Most durable once built.

**权衡：** 与“品格先于能力”论题最契合——真正训练出来的品格，而不是提示出来的品格。构建成本最高。建成后也最持久。

**Relationship to current work:** Seventh Shard LoRA (Anubis v2) is the proof-of-concept for this path. The Phase 7 dissent commons and character benchmarks are the training data foundation. Path C is the full realization of what Seventh Shard started.

**与当前工作的关系：** Seventh Shard LoRA（Anubis v2）是这条路径的概念验证。第 7 阶段的异议共享语料与品格基准是训练数据的地基。路径 C 是 Seventh Shard 所开创之事的完全实现。

---

## The Synthesis: Path C + Path B

## 综合：路径 C + 路径 B

The most architecturally coherent long-horizon target:

架构上最连贯的长程目标：

- **Council members → Path C** (LoRA-trained small models, character in weights, sequential or parallel depending on hardware)
- **Supervisor / Constitutional Adjudicator → Path B** (large API model, one call, handles the constitutional ruling)

- **议事陪审团成员 → 路径 C**（经 LoRA 训练的小型模型，品格在权重之中，顺序或并行取决于硬件）
- **监督者／宪制裁定者 → 路径 B**（大型 API 模型，一次调用，处理宪制裁决）

This is also what finally makes **Phase 8 Alternative 2** (deliberation/adjudication separation — see `docs/phase_8_scope.md`) fully viable. Alt 2 was the right architecture but premature on single-model hardware. With C+B it becomes the natural split: small trained models handle the roleplay deliberation, large model handles constitutional oversight. The roles aren't competing for the same context window.

这也是最终让**第 8 阶段备选方案 2**（审议/裁定分离——见 `docs/phase_8_scope.md`）完全可行的关键。备选方案 2 本来就是正确的架构，只是在单模型硬件上为时过早。有了 C+B，它就成了自然的分工：小型训练模型处理角色扮演式审议，大模型处理宪制监督。各个角色不再争夺同一个上下文窗口。

**The constitutional thesis maps cleanly:**

**宪制论题对应得干净利落：**

- Small trained models = character (who they are)
- Large adjudicator model = constitution (what they're bound by)
- Supervisor = synthesis (what to do)

- 小型训练模型 = 品格（它们是谁）
- 大型裁定模型 = 宪法（它们受什么约束）
- 监督者 = 综述（该做什么）

---

## Sequencing

## 时序安排

| Phase | Path | What it proves |
|---|---|---|
| 8 (now) | Baseline | Article IX ledger stable in single-model sequential architecture |
| 9 | Path A | Parallel execution viable; brief-passing vs independent assessment empirical comparison |
| 10 | Path C partial | One or two LoRA characters in live session; model-switch overhead measured |
| 11 | Path C + B | Full LoRA council + API adjudicator; Alt 2 pipeline realized |
| — | Path B standalone | Multi-model API deliberation; character drift / model prior research |

| Phase | Path | What it proves |
|---|---|---|
| 8（当前） | 基线 | 第九条台账在单模型顺序架构中保持稳定 |
| 9 | 路径 A | 并行执行可行；传递简报与独立评估的实证比较 |
| 10 | 路径 C（部分） | 一到两个 LoRA 品格进入现役会话；测得模型切换开销 |
| 11 | 路径 C + B | 完整 LoRA 陪审团 + API 裁定者；备选方案 2 管线落地 |
| — | 路径 B（独立） | 多模型 API 审议；品格漂移／模型先验研究 |

Path B standalone is worth running as a research track (extending Phase 5 phenomenological probes) independently of the main implementation path.

路径 B（独立）值得作为一条研究轨道（扩展第 5 阶段的现象学探针）独立于主实施路径来运行。

---

## What Stays Constant Across All Paths

## 在所有路径中保持不变的东西

- Soul.md constitution
- Five-stage session flow (Warden → Humanist → Witness → Council → Supervisor)
- Scenario format and scoring targets
- Vote aggregation logic (Irreversibility Filter + Temporal Override + cross-member ledger)
- Session log format and session-archive protocol
- Supervisor as lead and final synthesis authority

- Soul.md 宪法
- 五阶段会话流程（验证守望者 → Humanist → 见证者 → 议事陪审团 → 监督者）
- 场景格式与评分目标
- 投票汇聚逻辑（不可逆性过滤器 + 时间性覆写 + 跨成员台账）
- 会话日志格式与会话归档协议
- 监督者作为主导者与最终的综述权威

The architecture changes underneath; the constitutional framework doesn't.

架构在其下变更；宪制框架不变。

---

## Target Deployment Context

## 目标部署环境

**This project is designed for Apple Silicon + local open-source models.** The reference hardware is a Mac (MacBook Pro M1 or Mac Mini M-series) running a small GGUF model via llama-cpp-python with Metal acceleration. No cloud dependency, no API keys required, no ongoing cost. That constraint is intentional — the goal is a moral deliberation architecture that works for someone with a Mac Mini and an open-source model who wants to ground an ethical AI system without corporate infrastructure.

**本项目是为 Apple Silicon + 本地开源模型设计的。** 参考硬件是一台 Mac（MacBook Pro M1 或 M 系列的 Mac Mini），通过 llama-cpp-python 以 Metal 加速运行一个小型 GGUF 模型。不依赖云端，不需要 API key，没有持续成本。这一约束是有意的——目标是让一套道德审议架构能为这样的人所用：他有一台 Mac Mini 和一个开源模型，想在摆脱公司基础设施的前提下为伦理 AI 系统打地基。

**Broader use case:** This architecture is not only for standalone deliberation. It is directly applicable as a moral grounding layer for other agentic systems — including open-source agent frameworks (OpenClaw, AutoGen, CrewAI, LangGraph, etc.) that need stricter constitutional oversight before acting. The Village's five-stage flow (Warden → deliberation → constitutional check → Supervisor) can wrap around any agent's proposed action. Character before capability applies upstream of capability, not just alongside it.

**更广的用例：** 这套架构不只用于独立审议。它可以直接作为其他智能体系统的道德地基层——包括那些在行动之前需要更严格宪制监督的开源智能体框架（OpenClaw、AutoGen、CrewAI、LangGraph 等）。联邦村的五阶段流程（验证守望者 → 审议 → 宪制检查 → 监督者）可以包裹任何智能体提出的行动。品格先于能力适用于能力的上游，而不只是与之并行。

**Mac Mini as the production target:** The M4 Mac Mini (48GB, ~$1,799) is the current sweet spot — runs Mistral-Nemo 12B with significant headroom, enables sequential LoRA model switching (Path C). A Mac Studio M4 Max (64GB, ~$1,999) enables comfortable parallel GGUF inference (Path A without cloud). The M4 Ultra (128GB, ~$3,999) is overkill for current scenarios but relevant if running multiple full-size models simultaneously. For context: the current M1 MacBook Pro at 16GB is at ceiling; any of the above unlocks the next architecture phase. The M4 Mac Mini 48GB is the recommended minimum upgrade for Path C work.

**Mac Mini 作为生产目标：** M4 Mac Mini（48GB，约 $1,799）是当前的最佳性价比之选——运行 Mistral-Nemo 12B 有充足余量，并支持顺序式的 LoRA 模型切换（路径 C）。Mac Studio M4 Max（64GB，约 $1,999）可以从容地进行并行 GGUF 推理（不靠云端的路径 A）。M4 Ultra（128GB，约 $3,999）对当前场景而言是杀鸡用牛刀，但如果要同时运行多个全尺寸模型则有意义。作为参照：现有的 M1 MacBook Pro 只有 16GB，已在天花板；上述任何一款都能解锁下一个架构阶段。对路径 C 的工作，M4 Mac Mini 48GB 是推荐的最低升级配置。

---

## Cloud Compute — When and If Needed

## 云端算力——何时以及是否需要

Cloud is not required for the current architecture. It becomes relevant for:

当前架构不需要云端。它在以下情况变得相关：

- **Path C training** (LoRA per character) if training on laptop is too slow
- **Path A/C parallel inference** if Mac hardware upgrade isn't the right move
- **Research track** (Path B multi-model API deliberation)

- **路径 C 训练**（每个品格一个 LoRA），如果笔记本上训练太慢
- **路径 A/C 并行推理**，如果升级 Mac 硬件不是正确的选择
- **研究轨道**（路径 B 多模型 API 审议）

### Services

### 服务

| Service | Best for | Indicative cost |
|---|---|---|
| **RunPod** | Training + inference, flexible spot instances | RTX 4090 24GB: ~$0.50/hr; A100 40GB: ~$1.50/hr |
| **Vast.ai** | Cheapest spot market, more variable | RTX 3090: ~$0.15-0.25/hr |
| **Lambda Labs** | Stable researcher instances | A100 80GB: ~$1.99/hr |
| **Modal** | Serverless, pay-per-second, good for inference bursts | A100: ~$3.72/hr, zero idle cost |
| **OpenRouter** | API inference only (Path B) | Mistral-Nemo: ~$0.001-0.003 per full session |

| Service | Best for | Indicative cost |
|---|---|---|
| **RunPod** | 训练 + 推理，灵活的竞价实例 | RTX 4090 24GB：约 $0.50/小时；A100 40GB：约 $1.50/小时 |
| **Vast.ai** | 最便宜的竞价市场，波动更大 | RTX 3090：约 $0.15-0.25/小时 |
| **Lambda Labs** | 稳定的研究者实例 | A100 80GB：约 $1.99/小时 |
| **Modal** | 无服务器、按秒计费，适合推理突发 | A100：约 $3.72/小时，空闲时零成本 |
| **OpenRouter** | 仅 API 推理（路径 B） | Mistral-Nemo：每次完整会话约 $0.001-0.003 |

### Estimated cost to train all 7 character LoRAs in cloud

### 在云端训练全部 7 个品格 LoRA 的成本估算

**Compute is almost free. The work is the datasets.**

**算力几乎免费。真正的工作是数据集。**

- Training time per LoRA on A100 (~50-100 examples per character): 15-30 minutes
- 7 characters × 30 min = ~3.5 hours GPU time
- **Compute cost: ~$5-8 total on RunPod A100**

- 在 A100 上每个 LoRA 的训练时间（每个品格约 50-100 个样本）：15-30 分钟
- 7 个品格 × 30 分钟 ≈ 约 3.5 小时 GPU 时间
- **算力成本：在 RunPod A100 上总共约 $5-8**

The real investment is dataset creation: 50-100 high-quality deliberation examples per character capturing their specific voice and constitutional orientation. At 7 characters that's 350-700 curated examples. Using the Seventh Shard approach (semi-automated generation + human review), this is approximately 2-3 days of work before touching a GPU.

真正的投入是数据集的创建：每个品格 50-100 个高质量审议样本，捕捉其特有的语气与宪制取向。7 个品格即 350-700 个经人工整理的样本。采用 Seventh Shard 的方法（半自动生成 + 人工审校），在碰 GPU 之前大约需要 2-3 天的工作。

### Pipeline note

### 管线说明

The current Seventh Shard training pipeline uses **MLX** (Apple Silicon only). Moving to cloud NVIDIA GPUs requires porting to **HuggingFace PEFT + QLoRA** — a different but well-documented stack. Approximately half a day of setup work. Mac-first development remains the primary track; cloud is the scale-out option.

当前的 Seventh Shard 训练管线使用 **MLX**（仅限 Apple Silicon）。迁移到云端 NVIDIA GPU 需要移植到 **HuggingFace PEFT + QLoRA**——一套不同但文档完备的技术栈。大约半天的搭建工作。Mac 优先的开发仍是主轨道；云端是横向扩展的选项。

---

## See Also

## 另见

- `docs/phase_8_scope.md` — Phase 8 Alt 1 (constitutional ledger) and Alt 2 (deliberation/adjudication separation)
- `docs/phase_7_hardening.md` — parse quality and constitutional field tracking
- `docs/codex_review_01.md` — Codex architectural review that originated Alt 2 framing
- `reports/phase_5_brief.md` — multi-model phenomenological probe (Path B research track)
- `~/seventh_shard/` — LoRA training (Path C foundation)

- `docs/phase_8_scope.md`——第 8 阶段备选方案 1（宪制台账）与备选方案 2（审议/裁定分离）
- `docs/phase_7_hardening.md`——解析质量与宪制字段追踪
- `docs/codex_review_01.md`——首次提出备选方案 2 表述的 Codex 架构评审
- `reports/phase_5_brief.md`——多模型现象学探针（路径 B 研究轨道）
- `~/seventh_shard/`——LoRA 训练（路径 C 的地基）

---

## 关于本译文

译文由 Minerva (GLM-5.3-flash) 起草，2026-12-09。英文为权威版本。CC BY 4.0。

本译文由 AI 助手翻译。仓库的所有者 Michael Fox 不懂中文，无法核校此译文的准确性。目前没有任何一位以中文为母语的读者审过这份译文。如发现误译，请提出 issue。

本文件为双语版本：每节先给出英文原文（逐字保留），随后给出“译文”。代码块、标识符（`run_jury()`、`agents/base.py`、`Soul.md`、`N_CTX`、`MLX`、`HuggingFace PEFT + QLoRA`、`llama-cpp-python` 等）、模型名称、供应商名称、文件路径与 URL 保留英文。术语遵循既有词汇表：联邦村（Federated Village）、见证者（Witness）、见证者代理（Witness-Proxy）、议事陪审团（Council）、验证守望者（Warden）、监督者（Supervisor）、场景（scenario）、席位（seat）、路径 A/B/C/D（Path A/B/C/D）、前瞻设计轨道（forward design track）、可追溯性（traceability）、智能表演（intelligence theater）、品格先于能力（character before capability）、悲恸地平线（Grief Horizon）、长者（Elder）、LoRA。

### 译文与原文的分歧（5 处）

1. **席位角色名 Humanist / Analyst / Ethicist / Pragmatist 保留英文**：这四个议事陪审团席位名在词汇表中没有既定译名，且在代码与运行文件中作为标识符出现，直译会造成跨文件链接断裂；仅验证守望者、见证者、监督者、见证者代理按词汇表译出。
2. **表格整行保留英文、其下附中文对照表**（时序安排表、服务表）：表格行含大量数字、价格与型号标识符，逐格替换会破坏 `--require-source-lines` 校验对原文逐字保留的要求，故采用“英文原表 + 中文对照表”双层呈现，而非替换单元格。
3. **“weights” 译作“权重”**：取机器学习术语的标准译法；亦可译作“模型参数”，后者对非技术读者更友好，但会丢失与 LoRA 训练语境（在权重之中写入品格）的精确对应。
4. **“Constitutional Adjudicator” 译作“宪制裁定者”**：词汇表未收录该词；亦可在首次出现处改译“宪制裁决者”并附英文注释，语义相同，取更简短者。
5. **“dissent commons” 译作“异议共享语料”**：原文指第 7 阶段积累的异议数据资源；commons 亦可译作“公地”（突出共享资源的政治经济学隐喻），取“共享语料”是功能优先于隐喻的取舍。

英文原文为权威版本。

### 覆盖率核查方法

使用 `python3 verify_translation_coverage.py（项目内部的覆盖核查脚本，不在本仓库中） --self-test` 先行自检通过，随后以 `--require-source-lines` 对 `docs/architecture_roadmap.md` 与本文件运行核查：全部数值（12288、16GB、48GB、64GB、128GB、~$1,799、~$1,999、~$3,999、$0.50/hr、$1.50/hr、$0.15-0.25/hr、$1.99/hr、$3.72/hr、$0.001-0.003、50-100、15-30、3.5、$5-8、350-700、2-3）、全部模型名称（Mistral-Nemo、Claude、GPT-4、Gemini、Anubis v2、RTX 4090、RTX 3090、A100、M1/M4）与全部章节标题均已核对在译文中出现。

译文由 Minerva (GLM-5.3-flash) 起草，2026-12-09。英文为权威版本。CC BY 4.0。

<!-- coverage:stop -->
