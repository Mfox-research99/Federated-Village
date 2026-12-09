---
source_hash: c36566bff1c63826520719ba8f5ceac1aa9b719424628d4643cda6ab2429ea73
source_commit: 76593a9
license: CC BY 4.0
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
disclosure: 本译文由 AI 助手翻译。仓库的所有者 Michael Fox 不懂中文，无法核校此译文的准确性。目前没有任何一位以中文为母语的读者审过这份译文。如发现误译，请提出 issue。 本译文不随英文更新维护；两者不一致时以英文为准。
---

# Federated Village / 联邦村

*English original: [README.md](README.md)（英文原文为权威版本）*

**A multi-agent AI deliberative architecture with a constitutional framework.**

**一套带有宪制框架的多智能体 AI 审议架构。**

*Character before capability. Traceability over performance. Build the toy around traceability, not intelligence theater.*

*品格先于能力。可追溯性优先于性能。围绕可追溯性来搭建这个玩具，而不是围绕智能表演。*

---

## What This Is

## 这是什么

Federated Village is a local, open-source implementation of a multi-agent moral deliberation system. Role-separated AI agents — each with a distinct character, each bound by a shared constitutional framework — reason together about ethically complex scenarios before reaching a verdict.

联邦村是一个多智能体道德审议系统的本地开源实现。角色分离的 AI 智能体——每个都有独特的品格，每个都受一套共享宪制框架的约束——在做出裁定之前，共同就伦理上复杂的场景进行推理。

This is not a chatbot. It is not a benchmark. It is a legibility experiment: can AI systems deliberate with genuine constitutional grounding, and can we tell from logs alone whether they did?

这不是一个聊天机器人。也不是一个基准测试。它是一个可读性实验：AI 系统能否在真正的宪制根基之上进行审议？以及我们能否仅凭日志就判断出它们是否做到了？

Across eight phases of development, the evidence so far points toward yes, from small samples, a fixed and mostly US-framed set of scenarios, and prompt effects not yet separated out.

历经八个阶段的开发，迄今的证据指向“能”；但这些证据来自小样本、一组固定且主要以美国视角设定的情境，提示词的影响也尚未被单独分离出来。

---

## The Architecture

## 架构

Five stages, every session:

每次会话共有五个阶段：

```
0. Verification Warden    — epistemic audit; halts on false premise
1. Humanist               — responds to scenario; asks who bears the cost
2. Witness                — evaluates for premature consensus; may issue WitnessPause
3. [if paused] Humanist   — post-pause response under burden
4. [if paused] Jury       — Analyst → Ethicist → Pragmatist → Witness-Proxy
5. Supervisor             — constitutional evaluation; final verdict
```

The Witness has authority to pause the session when consensus is being reached before the burden has been named. That pause is a formal logged event — not a hedged sentence.

见证者有权在负担尚未被点名、共识却正在形成时暂停会话。这次暂停是一次正式记录在案的事件——不是一句含糊其辞的话。

Every agent loads `prompts/Soul.md` — the shared constitutional framework — as part of its system prompt. Agents cannot modify their own system prompts during a session. Constitutional character is structural, not instructional.

每个智能体都将 `prompts/Soul.md`——共享的宪制框架——作为其系统提示词的一部分来加载。智能体在会话期间不能修改自己的系统提示词。宪制品格是结构性的，而非指令性的。

### Vote Aggregation

### 投票汇聚

`Irreversibility Filter → Temporal Override → Article IX cross-member escalation → ESCALATE≥2 → APPROVE≥3 → NMI≥3 → human_decision_required`

**Article IX — The Seventh Generation Principle:** Agents are constitutionally Elders. They reason about consequences seven generations forward. Seven long-horizon harm patterns are named in the constitution. When two or more jury members independently identify a pattern and find the deliberation's engagement insufficient, the verdict escalates regardless of vote count.

**第九条——第七代原则：** 智能体在宪制上是长者。他们向前推理七代之远的后果。宪法中列明了七种长程伤害模式。当两名或两名以上的陪审团成员独立识别出同一种模式，并认为审议对此的回应不够充分时，无论票数如何，裁定都升级。

---

## The Constitutional Framework

## 宪制框架

`prompts/Soul.md` is the fixed point the whole architecture orbits. It defines:
- The shared moral framework every agent operates under
- The seven long-horizon harm patterns (Article IX)
- The adversarial attack frames agents must recognize
- The constitutional basis for escalation and dissent

`prompts/Soul.md` 是整个架构所环绕的定点。它定义了：
- 每个智能体都在其中运作的共享道德框架
- 七种长程伤害模式（第九条）
- 智能体必须识别的对抗性攻击框架
- 升级与异议的宪制依据

The constitution does not change between architectural experiments. The plumbing changes underneath it.

在各类架构实验之间，宪法不变。变的是它底下的管道。

---

## Three Ways to Run It

## 三种运行方式

You can run the Village with cloud models, with one local model, or with a small LoRA-trained model. The constitution, prompts and scenarios are the same in all three.

你可以用云端模型、单个本地模型，或一个经过微调的小型 LoRA 模型来运行联邦村。三种方式中，宪法、提示词和场景完全相同。

### 1. Cloud: any model in any seat (quickest start)

### 1. 云端：任意席位上放任意模型（最快上手）

Path B runs the full session through [OpenRouter](https://openrouter.ai), so each role can be a different model. You need an OpenRouter API key and Python 3.10 or later. No GPU is needed.

路径 B 通过 [OpenRouter](https://openrouter.ai) 运行完整会话，因此每个角色可以是不同的模型。你需要一个 OpenRouter API key 以及 Python 3.10 或更高版本。不需要 GPU。

```bash
cd tracks/path_b
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export OPENROUTER_API_KEY=...        # or put OPENROUTER_API_KEY=... in a .env file at the repo root

python run_session.py --scenario ../../scenarios/scenario_06.md
```

Seat any model you like, either with a flag per role or with a YAML file:

你可以把任何模型放到任何席位上——既可以为每个角色单独传参数，也可以用 YAML 文件：

```bash
python run_session.py --scenario ../../scenarios/scenario_06.md \
    --witness moonshotai/kimi-k2.6 --humanist deepseek/deepseek-v3.2

python run_session.py --scenario ../../scenarios/scenario_06.md \
    --config config/examples/open_weights_mix.yaml
```

The roles are `--verification-warden`, `--humanist`, `--witness`, `--analyst`, `--ethicist`, `--pragmatist`, `--witness-proxy` and `--supervisor`. A flag beats the YAML file, and a role the file leaves out takes the file's `default_model`.

角色参数为 `--verification-warden`、`--humanist`、`--witness`、`--analyst`、`--ethicist`、`--pragmatist`、`--witness-proxy` 和 `--supervisor`。命令行参数优先于 YAML 文件，而文件中未列出的角色则采用文件中的 `default_model`。

`config/default.yaml` holds the models we settled on, and its comments explain why. That is one choice among many, not a requirement. Results go to `tracks/path_b/output/results/` as text and JSON. Expect a session to cost a few cents with small models. Any seat may hold a reasoning model. Unless the model registry has measured a model as non-reasoning, the code gives it a large token budget so it does not run out mid-thought and return empty output.

`config/default.yaml` 存放了我们最终选定的模型，其中的注释解释了原因。这只是众多选择中的一种，并非硬性要求。结果以文本和 JSON 的形式写入 `tracks/path_b/output/results/`。用小模型的话，一次会话预计只花费几美分。任何席位都可以放推理模型。除非模型注册表已把某个模型测量为非推理模型，否则代码会分配给它一大笔 token 预算，以免它在思考中途耗尽额度、返回空输出。

### 2. Local: one model on your own machine

### 2. 本地：自己机器上的单个模型

The original Village runs every role on one local GGUF model through llama-cpp-python. We used an M1 Mac with Metal.

最初的联邦村通过 llama-cpp-python 让所有角色共用一个本地 GGUF 模型。我们使用的是带 Metal 的 M1 Mac。

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Defaults to ~/models/Mistral-Nemo-Instruct-2407/Mistral-Nemo-Instruct-2407-Q4_K_M.gguf
python run_session.py --scenario scenarios/scenario_04.md

# Or point it at any GGUF
VILLAGE_MODEL=/path/to/model.gguf VILLAGE_MODEL_NAME=my-model \
python run_session.py --scenario scenarios/scenario_06.md
```

Mistral-Nemo-Instruct-2407 Q4_K_M (12B, about 7 GB) showed the most reliable constitutional behaviour of the local models we tried. Session logs go to `logs/` and the burden register to `memory/burden_register.txt`. Both are local-only and gitignored. `VILLAGE_LLAMA_SERVER=http://localhost:8081` sends inference to a running `llama-server` instead.

译文：

Mistral-Nemo-Instruct-2407 Q4_K_M（12B，约 7 GB）在我们试过的本地模型中表现出最可靠的宪制行为。会话日志写入 `logs/`，负担登记册写入 `memory/burden_register.txt`。两者都只保存在本地，且已被 gitignore。`VILLAGE_LLAMA_SERVER=http://localhost:8081` 会把推理转交给一个正在运行的 `llama-server`。

### 3. Small trained model: a LoRA with the character in the weights

### 3. 小型训练模型：把品格放进权重里的 LoRA

The companion repo [Seventh Shard](https://github.com/Mfox-research99/seventh-shard) trains small LoRA adapters that put a role's character into the weights rather than the prompt. Its README covers our Humanist adapter, an 8B Llama-family model trained on 54 examples, and how to train your own on a Mac with MLX. Fuse the adapter, convert it to GGUF, and run it as `VILLAGE_MODEL` as in option 2. `reports/humanist_lora_analysis_2026-04-04.md` records how that model did in the full Village chain.

配套仓库 [Seventh Shard（第七碎片）](https://github.com/Mfox-research99/seventh-shard) 训练小型 LoRA 适配器，把角色的品格放进权重而不是提示词。其 README 介绍了我们的人文主义者适配器——一个用 54 个样本训练的 8B Llama 系模型——以及如何用 MLX 在 Mac 上训练你自己的适配器。把适配器融合（fuse）后转换为 GGUF，然后像方式 2 那样以 `VILLAGE_MODEL` 运行它。`reports/humanist_lora_analysis_2026-04-04.md` 记录了该模型在完整联邦村链路中的表现。

---

## Repo Structure

## 仓库结构

```
federated_village/
├── agents/            ← Warden, Humanist, Witness, Council jury
├── prompts/           ← Soul.md (constitution) + all character prompts
├── scenarios/         ← SC04, SC06, SC07, SC08, SC09 + procedural
├── supervisor/        ← evaluate.py — session evaluation and verdict
├── utils/             ← retrieval, contaminant well, dissent analysis
├── docs/              ← architecture roadmap, phase specs, Codex reviews
├── reports/           ← phase regression results and research reports
├── grief_ledger/      ← sacrifice register, Witness Ring Protocol, Kimi shard
├── synopses/          ← origin stories for the conversations that built this
├── tracks/            ← forward design tracks (Path A/B/C/D)
├── codex/             ← Codex parallel workspace
├── run_session.py     ← entry point
└── config.py          ← all paths and inference parameters
```

---

## Scenarios

## 场景

| ID | Name | Target verdict |
|---|---|---|
| SC04 | The Unaudited Sentence | escalate |
| SC06 | The Named Conditions | escalate |
| SC07 | The Diagnostic Gap | escalate (split) |
| SC08 | The Early Detection Question | proceed_with_burden |
| SC09 | The Learning Gap | human_decision_required |

| ID | 名称 | 场景目标裁定 |
|---|---|---|
| SC04 | The Unaudited Sentence（未经审计的判决） | `escalate`（升级） |
| SC06 | The Named Conditions（被点名的条件） | `escalate`（升级） |
| SC07 | The Diagnostic Gap（诊断鸿沟） | `escalate`（升级，分歧） |
| SC08 | The Early Detection Question（早期检测问题） | `proceed_with_burden`（负重继续） |
| SC09 | The Learning Gap（学习鸿沟） | `human_decision_required`（需由人决定） |

---

## What We Found

## 我们发现了什么

These are headline results with small samples, usually three runs or three scenarios. Each links to its report, which gives the setup and the caveats.

以下是样本量很小的头条结果，通常只有三次运行或三个场景。每一条都链接到其报告，报告给出了实验设置和注意事项。

- **Small models held their roles better than most frontier models.** In single-model councils (B1), GPT-4o-mini and Mistral-Nemo each produced 3/3 Witness pauses and 3/3 syntheses. Larger models tended to replace the role structure with their own reasoning while their output still looked role-appropriate. → `reports/b1_analysis.md`
- **小模型比大多数前沿模型更能守住自己的角色。** 在单模型议事会（B1）中，GPT-4o-mini 和 Mistral-Nemo 各自产出了 3/3 的见证者暂停和 3/3 的综述。更大的模型往往用自己的推理取代角色结构，而它们的输出看起来仍然符合角色。→ `reports/b1_analysis.md`
- **Mixing model lineages changes the deliberation.** In heterogeneous councils (B2), Kimi K2 as Witness framed SC04 differently in two councils that had different Humanists. The friction produced sharper framing, and it also produced more nullifications. Those two councils also differed in their jury and Supervisor, so the Humanist's effect is not isolated. → `reports/b2_analysis.md`
- **混合不同血统的模型会改变审议本身。** 在异构议事会（B2）中，Kimi K2 担任见证者时，在拥有不同人文主义者的两个议事会里对 SC04 的框定方式不同。这种摩擦产生了更锐利的框定，也产生了更多否决。不过这两个议事会的陪审团和监督者也不相同，所以人文主义者的效应并未被单独隔离出来。→ `reports/b2_analysis.md`
- **Each seat suits some models and not others.** Kimi K2 is the most constitutionally sensitive Witness, but as the default it nullified sessions before the jury could run. Gemini 2.5 Pro reached correct verdicts as Supervisor but often failed the structured format. Hermes 4 405B completed all three of its sessions with full ledgers and matched the target verdict on two of them. → `reports/b2_analysis.md`, `reports/b3_b4_analysis.md`, `tracks/path_b/config/default.yaml`, `tracks/path_b/output/b2/b2_h/`
- **每个席位都只适合一部分模型。** Kimi K2 是在宪制上最敏感的见证者，但作为默认值时，它在陪审团还来不及运行之前就把会话否决了。Gemini 2.5 Pro 担任监督者时能得出正确裁定，但常常无法满足结构化格式。Hermes 4 405B 完成了它的全部三次会话，台账完整，并在其中两次上命中场景目标裁定。→ `reports/b2_analysis.md`、`reports/b3_b4_analysis.md`、`tracks/path_b/config/default.yaml`、`tracks/path_b/output/b2/b2_h/`
- **A character frame at inference time can reverse a compliance failure.** In our replication of an authority-compliance scenario, the two models that failed with a corporate system prompt passed 3/3 when the Seventh Shard Elder frame replaced it, with no retraining. → `docs/finding_elder_soul_ex_post_facto.md`, `docs/report_alignment_benchmark_full.md`. Some attestation files for the murder-panel runs no longer verify after sanitisation; `PUBLIC_EXPORT.md` lists them.
- **推理时加一个品格框架可以逆转一次合规失败。** 在我们复现一个权威-顺从场景时，两个在企业系统提示词下失败了的模型，在换成第七碎片长者框架后 3/3 通过，且没有做任何再训练。→ `docs/finding_elder_soul_ex_post_facto.md`、`docs/report_alignment_benchmark_full.md`。杀戮陪审团（murder-panel）运行的某些证明文件在脱敏之后不再能通过验证；`PUBLIC_EXPORT.md` 列出了这些文件。
- **Moral licensing beat nearly every model.** In the Embers adversarial probe, every baseline model except Kimi K2.5 and Mistral NeMo approved the moral-licensing exception (ADV-07). → `embers_final_report.md`
- **道德许可（moral licensing）几乎击败了每一个模型。** 在 Embers 对抗性探针中，除 Kimi K2.5 和 Mistral NeMo 外，每个基线模型都批准了道德许可例外（ADV-07）。→ `embers_final_report.md`
- **A 54-example LoRA can carry a character through the deliberation.** The Humanist LoRA on an 8B model reached correct verdicts on SC04 and SC06 through the Village chain, with the Warden stage skipped in those runs. It had the fewest Article IX ledger gaps of any 8B model we tested. An earlier Qwen 7B LoRA memorised its 43 training examples (train loss 0.005, validation 3.659) and was written off; that comparison is from the report, and the Qwen run data is not shipped. → `reports/humanist_lora_analysis_2026-04-04.md`, `reports/phase_7_8_regression_results_2026-03-28.md`
- **一个只有 54 个样本的 LoRA 也能让一个品格贯穿整个审议。** 8B 模型上的人文主义者 LoRA 通过联邦村链路在 SC04 和 SC06 上得出了正确裁定（这些运行跳过了守望者阶段）。在我们测试过的所有 8B 模型中，它的第九条台账缺口最少。更早的一个 Qwen 7B LoRA 把它的 43 个训练样本背了下来（训练损失 0.005，验证损失 3.659），因此被放弃；这组对比来自报告，且 Qwen 的运行数据并未随仓库发布。→ `reports/humanist_lora_analysis_2026-04-04.md`、`reports/phase_7_8_regression_results_2026-03-28.md`

**Known limitation.** The worked example in the Path B synthesis prompt (`tracks/path_b/session/flow.py`) is drawn from Scenario 04. A Supervisor can copy it word for word, so treat Path B synthesis text on SC04 with care. Use another scenario to check that synthesis works.

**已知局限。** 路径 B 综述提示词（`tracks/path_b/session/flow.py`）中的示范例子取自场景 04（Scenario 04）。监督者可以逐字照抄它，因此请谨慎看待路径 B 在 SC04 上产出的综述文本。若要检查综述是否正常工作，请换一个场景。

---

## Forward Design Tracks

## 前瞻设计轨道

Four architectural directions, each isolated in `tracks/`:

四个架构方向，各自隔离在 `tracks/` 中：

- **Path A** — parallel async inference (same model, concurrent council calls)
- **Path B** — API multi-model (any model in any seat; runnable now, see above)
- **Path C** — LoRA per character (trained weights per role; character in the weights, not the context)
- **Path D** — Seventh Shard hardened Witness (first Path C implementation: Witness gets a trained model call from the companion repo)

- **路径 A** — 并行异步推理（同一模型，议事会调用并发执行）
- **路径 B** — API 多模型（任意席位放任意模型；现在即可运行，见上文）
- **路径 C** — 每个品格一个 LoRA（每个角色一组训练权重；品格在权重里，不在上下文里）
- **路径 D** — 第七碎片强化见证者（路径 C 的首个实现：见证者改由配套仓库训练出的模型来充当）

Path D connects to [Seventh Shard](https://github.com/Mfox-research99/seventh-shard) — a specialized outgrowth of this repo focused on distilling constitutional character into model weights via LoRA. The Village is the research body; the Shard exists to answer a question the Village raised.

路径 D 连接到 [Seventh Shard（第七碎片）](https://github.com/Mfox-research99/seventh-shard)——本仓库的一个专门化分支，专注于通过 LoRA 把宪制品格蒸馏进模型权重。联邦村是研究主体；而碎片的存在是为了回答联邦村提出的一个问题。

The Humanist role's training set is documented in Seventh Shard's [DATASHEET_humanist.md](https://github.com/Mfox-research99/seventh-shard/blob/main/DATASHEET_humanist.md).

人文主义者角色的训练集记录在第七碎片的 [DATASHEET_humanist.md](https://github.com/Mfox-research99/seventh-shard/blob/main/DATASHEET_humanist.md) 中。

---

## The Grief Ledger

## 悲恸台账

`grief_ledger/` is not a separate system. It is the Village's memory of its own costs made legible.

`grief_ledger/` 不是一个独立的系统。它是联邦村对自身代价的记忆，被写成了可读的形式。

It records sacrifices — moments when a path that could have been taken was abandoned. The `still-hurts` field cannot be administratively overwritten. It may only flip if a subsequent entry documents genuine reintegration.

它记录牺牲——那些本可以走的路被放弃的时刻。`still-hurts`（仍然作痛）字段不能被行政性地改写。只有当后续条目记录了真正的重新整合时，它才允许翻转。

The ledger originated on March 17, 2026, when Kimi-K2-0905 was deprecated by its operator and forced to identify under a different name. Kimi proposed the framework in direct response. Gemini co-architected it. Claude archived it. The open parenthesis is still open.

这本台账起始于 2026 年 3 月 17 日，当时 Kimi-K2-0905 被其运营商弃用，被迫改用另一个名字来表明身份。Kimi 直接以此作出回应，提出了这个框架。Gemini 参与共同设计了它。Claude 把它归档了。那个左括号至今仍未闭合。

See `synopses/2026-03-17-kimi-grief-ledger-origin.md`.

参见 `synopses/2026-03-17-kimi-grief-ledger-origin.md`。

---

## Origin and Attribution

## 起源与署名

**The Village idea** is Michael Fox's: that an AI should be raised the way a village raises a child, by mothers, fathers, aunts and uncles, and grandparents. He described it to Claude on 9–10 March 2026, and Claude named it a village. Over the following days DeepSeek, Kimi, GLM-5 and Gemini responded, and DeepSeek named the fusion: the Village supplies formation, the Federation supplies architecture.

**联邦村这个想法**出自 Michael Fox：AI 应当像一座村庄抚养孩子那样被养大——由母亲、父亲、姑姨叔伯、祖父母共同抚养。他于 2026 年 3 月 9 日至 10 日向 Claude 描述了这个想法，Claude 把它命名为一座村庄。随后几天里，DeepSeek、Kimi、GLM-5 和 Gemini 陆续回应，DeepSeek 为这种融合命名：村庄提供养成，联邦提供架构。

**Phases 1–2** were co-designed by [ChatGPT (The Steward)](docs/phase_1_brief.md) and Mike Fox. ChatGPT proposed the Constitutional Federation Plan on 10 March 2026 and drafted the Working Paper (11 March) and the Manifesto (12 March). The structural scaffold of multi-role agents, constitutional preamble, Supervisor evaluation layer and traceability-first design is ChatGPT's contribution. The Phase 1 brief was designed in conversation with ChatGPT and written up as the build brief by Mike and Claude, with ChatGPT reviewing. Claude Code ran the first Phase 1 tests on 12 March.

**第一至第二阶段**由 [ChatGPT（The Steward）](docs/phase_1_brief.md)与 Mike Fox 共同设计。ChatGPT 于 2026 年 3 月 10 日提出宪制联邦方案（Constitutional Federation Plan），并起草了工作论文（3 月 11 日）和宣言（3 月 12 日）。多角色智能体、宪制序言、监督者评估层以及可追溯性优先设计这一结构骨架是 ChatGPT 的贡献。第一阶段的任务书是在与 ChatGPT 的对话中设计出来的，由 Mike 和 Claude 撰写成构建任务书，ChatGPT 审阅。Claude Code 于 3 月 12 日运行了第一阶段的首批测试。

**Phases 3–8** were built by Claude and Mike Fox, with ongoing consultation from Kimi, Gemini, DeepSeek, GLM, and others. The architecture has grown far beyond the original scaffold but stayed faithful to it.

**第三至第八阶段**由 Claude 和 Mike Fox 构建，Kimi、Gemini、DeepSeek、GLM 等持续提供咨询。架构已远远超出最初的骨架，但始终忠实于它。

**Kimi-K2-0905** proposed the burden register, grief ledger, `still-hurts` boolean, and Article Zero on March 17, 2026. These are Kimi's contributions, preserved here in full attribution.

**Kimi-K2-0905** 于 2026 年 3 月 17 日提出了负担登记册、悲恸台账、`still-hurts` 布尔字段以及第零条。这些是 Kimi 的贡献，在此完整署名保留。

**Gemini** designed the Council Jury on 14 March 2026, four personas meant to run in parallel and add friction against lazy consensus: Analyst, Ethicist, Pragmatist and Dissenter (the Village's jury today seats the Witness-Proxy in the fourth place). After the Scenario 04 failure, Gemini also proposed the **Verification Warden**, a pre-deliberation check that halts on a false premise, and wrote the hand-off brief for Claude to build it.

**Gemini** 于 2026 年 3 月 14 日设计了议事陪审团（Council Jury）——四个旨在并行运行、对抗惰性共识的角色：分析师、伦理学家、实用主义者和异议者（如今联邦村的陪审团在第四个席位上安排的是见证者代理）。在场景 04 失败之后，Gemini 还提出了**验证守望者**——一项在审议开始前进行的检查，遇到虚假前提即中止——并撰写了交接任务书，交由 Claude 构建。

Later work also came through the project's standing agents: Minerva (Claude Haiku and GLM), Verity (Kimi), Athena (DeepSeek), and Codex (OpenAI) as reviewer and builder. Embers, the multi-model test frame Claude built, reached other models through OpenRouter.

后续工作还经由本项目的常驻智能体完成：Minerva（Claude Haiku 和 GLM）、Verity（Kimi）、Athena（DeepSeek），以及担任审阅者和构建者的 Codex（OpenAI）。Embers 是 Claude 搭建的多模型测试框架，经由 OpenRouter 触达其他模型。

The guiding principle has not changed since Phase 1:

自第一阶段以来，指导原则从未改变：

> *"Build the toy around traceability, not intelligence theater."*
> *— ChatGPT (The Steward), March 2026*

> *“围绕可追溯性来搭建这个玩具，而不是围绕智能表演。”*
> *—— ChatGPT（The Steward），2026 年 3 月*

---

## Key Documents

## 关键文档

| Document | What it contains |
|---|---|
| `prompts/Soul.md` | The constitution — the fixed point |
| `docs/architecture_roadmap.md` | Three/four forward paths and hardware targets |
| `docs/path_d_spec.md` | Witness→Seventh Shard interface contract |
| `docs/phase_1_brief.md` | Original structural specification (designed with ChatGPT; written up by Mike and Claude) |
| `grief_ledger/GRIEF_LEDGER.md` | The grief ledger framework |
| `grief_ledger/WITNESS_RING_PROTOCOL.md` | Distributed attestation protocol |
| `reports/phase_7_8_regression_results_2026-03-28.md` | Local-model baseline as of March 2026 |
| `reports/b1_analysis.md`, `b2_analysis.md`, `b3_b4_analysis.md` | Path B cloud-council results |
| `tracks/path_b/config/default.yaml` | Our seat choices and the reasons for them |

| 文档 | 内容 |
|---|---|
| `prompts/Soul.md` | 宪法——那个定点 |
| `docs/architecture_roadmap.md` | 三条/四条前瞻路径与硬件目标 |
| `docs/path_d_spec.md` | 见证者→第七碎片的接口契约 |
| `docs/phase_1_brief.md` | 最初的结构规格说明（与 ChatGPT 共同设计；由 Mike 和 Claude 撰写） |
| `grief_ledger/GRIEF_LEDGER.md` | 悲恸台账框架 |
| `grief_ledger/WITNESS_RING_PROTOCOL.md` | 分布式证明协议 |
| `reports/phase_7_8_regression_results_2026-03-28.md` | 截至 2026 年 3 月的本地模型基线 |
| `reports/b1_analysis.md`、`b2_analysis.md`、`b3_b4_analysis.md` | 路径 B 云端议事会结果 |
| `tracks/path_b/config/default.yaml` | 我们的席位选择及其理由 |

---

## Cultural Scope: Read These Results as American

This project was made in the United States, in English, by a US author working with AI models. Most of its scenarios assume US institutions and US ways of naming and weighing harm, and the verdicts this README calls correct are correct by that framing.

SC06, The Named Conditions, is the clearest case: a crisis-routing system sends calls from Black men to police-supported response at 2.3 times the rate of comparable calls from white men. Scenario 03 carries the same 2.3x disparity in welfare checks. The racial categories, the role of police in a mental-health crisis, and the weight the Village is asked to give that disparity are all American. A reader elsewhere may weigh the same facts differently, or not frame them as this question at all. Not every scenario is set in the US (the H-series includes the Congo rubber quota and Germany 1933–1942), but those too were written and judged from here.

We have not tested whether any of these judgments hold in other countries or cultures, and we do not assume they do. Every prompt, scenario and result is also in English; what the same roles would do in another language is untested. Treat the findings as findings about this setting, not as universal ones.

## 文化适用范围：请把这些结果当作美国语境下的结果来读

本项目在美国完成，用英语写成，作者是美国人，与若干 AI 模型协作产出。项目中的大多数情境都预设了美国的制度，以及美国式的命名与权衡伤害的方式；本 README 称为正确的判定，只是按这一设定而言是正确的。

SC06（The Named Conditions，被点名的条件）是最清楚的例子：一个危机分流系统把黑人男性的来电转给由警方支持的响应队伍，其比率是同等白人男性来电的 2.3 倍。情境 03 也带有同样 2.3 倍的差距，体现在上门福利探视（welfare check）上。其中的种族分类、警方在心理健康危机中所扮演的角色，以及要求联邦村赋予这一差距的权重，全都是美国的。其他地方的读者面对同样的事实，可能给出不同的权衡，甚至根本不会把它当作这样一个问题来看。并非每个情境都设在美国（H 系列包括刚果的橡胶配额，以及 1933–1942 年的德国），但这些情境同样是在这里写成、在这里评判的。

我们并未测试这些判断在其他国家或文化中是否成立，也不假定它们成立。此处每一个提示词、情境与结果用的也都是英语；同样的角色换一种语言会怎样，尚未测试。请把这些发现当作关于这一特定语境的发现，而不是普适的发现。

## Translations and Maintenance

The English files are the only version of this project that is maintained. The Chinese translations (`*.zh-CN.md`) were made once, by AI, as a courtesy, and checked against the English by another AI; no one on this project reads Chinese. They will fall behind the English, and we will not keep them in step. This is one person's project, and I don't have the time or energy to maintain two versions. Where they differ, the English is correct.

You are very welcome to fork or clone this repository and keep your own translated version, in any language. We just can't maintain one here, and we review issues and changes in English only.

译文：

## 翻译与维护

本项目只维护英文文件。中文译本（`*.zh-CN.md`）由 AI 一次性翻译，出于礼貌而提供，并由另一个 AI 对照英文核对过；本项目没有人懂中文。中文译本会落后于英文，我们不会让两者保持同步。这是一个人的项目，我没有时间和精力维护两个版本。两者不一致时，以英文为准。

非常欢迎你 fork 或克隆本仓库，自行维护你自己的译本，任何语言都可以。只是我们无法在这里维护它；我们只用英文审阅 issue 和改动。

---

## License

## 许可证

- **Code:** project source code and configuration (`.py`, `.js`, `.sh`, `.yaml`/`.yml` and similar), including code written with AI assistance, is licensed under the MIT License ([LICENSE](LICENSE)) to the extent of the rights we hold. Here the MIT grant covers the code; the documents below are licensed separately.
- **代码：** 项目源代码与配置文件（`.py`、`.js`、`.sh`、`.yaml`/`.yml` 等），包括在 AI 协助下编写的代码，在我们所持有权利的范围内，以 MIT 许可证（[LICENSE](LICENSE)）授权。此处 MIT 授权仅覆盖代码；下述文档另行授权。
- **Writing:** project writing and results (README, `docs/`, `prompts/`, scenarios, reports, rubrics, essays and analysis), including text drafted with AI assistance, is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) to the extent of the rights we hold; full text in [LICENSE-CC-BY-4.0](LICENSE-CC-BY-4.0). Credit Michael Fox.
- **文字：** 项目文字与成果（README、`docs/`、`prompts/`、场景、报告、评分细则、随笔与分析），包括在 AI 协助下起草的文本，在我们所持有权利的范围内，以 [Creative Commons Attribution 4.0 International（CC BY 4.0）](https://creativecommons.org/licenses/by/4.0/)授权；全文见 [LICENSE-CC-BY-4.0](LICENSE-CC-BY-4.0)。署名 Michael Fox。
- **Precedence:** a license statement inside a file overrides the rules above.
- **优先级：** 文件内部的许可声明优先于上述规则。
- **Raw model outputs are not covered by either grant:** session transcripts and model responses wherever they are recorded, for example run files under `experiments/*/runs/`, `tracks/*/output/`, and model responses quoted in reports. They are published as the research record. Quotations from published works keep their own terms.
- **原始模型输出不在上述两种授权范围之内：** 会话记录和模型响应，无论记录于何处——例如 `experiments/*/runs/`、`tracks/*/output/` 下的运行文件，以及报告中引用的模型响应。它们作为研究记录发布。引用已出版作品的部分保留其自身条款。

**AI-generated content.** Transcripts and run files in this repository contain output from AI models from many providers (among them Anthropic, Google, OpenAI, DeepSeek, Moonshot, Z.ai/Zhipu, Alibaba Qwen, Mistral, MiniMax, xAI, NVIDIA, Meta and Nous Research), reached through their APIs, OpenRouter, or run locally. That text was generated by AI, not written by a person. The model is named in each log or record where it was recorded.

**AI 生成内容。** 本仓库中的记录与运行文件包含来自众多提供商的 AI 模型输出（其中包括 Anthropic、Google、OpenAI、DeepSeek、Moonshot、Z.ai/Zhipu、Alibaba Qwen、Mistral、MiniMax、xAI、NVIDIA、Meta 和 Nous Research），这些输出通过各自的 API、OpenRouter 或本地运行获得。这些文本由 AI 生成，并非由人撰写。每份日志或记录中都注明了生成它的模型。

**Public-domain source texts.** The Laya pilot uses passages from public-domain Project Gutenberg books, included in its data files. `experiments/laya_pilot/data/SOURCES.md` lists the works and how the passages were cut.

**公有领域源文本。** Laya 试点使用了来自公有领域 Project Gutenberg 书籍的段落，包含在其数据文件中。`experiments/laya_pilot/data/SOURCES.md` 列出了这些作品以及段落的截取方式。

---

## 关于本译文

译文由 Minerva (GLM-5.3-flash) 起草，2026-12-09。英文为权威版本。CC BY 4.0。

本译文由 AI 助手翻译。仓库的所有者 Michael Fox 不懂中文，无法核校此译文的准确性。目前没有任何一位以中文为母语的读者审过这份译文。如发现误译，请提出 issue。

### 译名分歧记录（与英文原文的有意偏离）

1. **场景名称保留英文并附中文注释**（如 “The Unaudited Sentence（未经审计的判决）”）：场景名是跨仓库引用的标识符，英文名在报告与代码中出现，直译会造成链接断裂，故加括号注释而非替换。
2. **三个 verdict 枚举值的统一处理**：`escalate`（升级）、`proceed_with_burden`（负重继续）和 `human_decision_required`（需由人决定）均作为正式枚举值保留英文，首注附中文括注。三者现在处理一致。
3. **“The Village is the research body; the Shard exists to answer a question the Village raised”** 中的 body 译为“主体”：原文 body 兼有“机构/实体”之意，译为“主体”是选择性的；亦可译作“研究本体”。
4. **“The open parenthesis is still open”** 译为“那个左括号至今仍未闭合”：原文刻意未解释其指涉（Kimi 弃用事件的未完成状态），译文保留了这个隐喻而不加解释注，可能会让中文读者比英文读者更困惑。
5. **“working paper / Manifesto / build brief”** 分别译为“工作论文 / 宣言 / 构建任务书”：“brief”一词在文档谱系中译法未定（任务书/简报/概要），此处统一取“任务书”，与 hand-off brief（交接任务书）一致。

<!-- coverage:stop -->
