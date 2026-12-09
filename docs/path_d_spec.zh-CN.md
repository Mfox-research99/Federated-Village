---
source: docs/path_d_spec.md
source_hash: 5aa240fd043238e83747012bd8d6e07456b4cd517109489f1458232659d58e90
source_commit: a005de4
language: zh-CN
license: CC BY 4.0
original_license: CC BY 4.0
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
disclosure: >-
  本译文不随英文更新维护；两者不一致时以英文为准。
  本文件为 docs/path_d_spec.md（提交 a005de4）的 zh-CN 机器辅助译本，由 Minerva
  (GLM-5.3-flash) 起草，未经人工审校。以英文原文为准；若译文与原文有歧义或
  出入，以原文为准。原文以 CC BY 4.0 许可发布，本译本沿用同一许可。
---

# Path D — Witness → Seventh Shard 接口规范（双语）

> **Bilingual layout:** each section shows the English source followed by the
> zh-CN rendering. Code blocks, identifiers, and file paths remain in English.

---

## English — Original

# Path D — Witness → Seventh Shard Interface Spec

**Status:** Design — not yet implemented
**Track:** `tracks/path_d/`
**Branch:** `track-d`
**Date:** 2026-03-29

## Overview

Path D wires the Seventh Shard trained model as the inference backend for the Witness
agent specifically. This creates the first runtime dependency between `federated_village`
and `seventh_shard`. This document is the binding interface contract between the two repos.

**Rule:** Both repos must satisfy this spec at all times. Any change to either side that
would break this contract must update this document before merging.

## 1. The Witness in the Current Architecture

Stage 2 of the 5-stage session flow:

1. Warden completes epistemic audit
2. **Witness** receives: system prompt (Soul.md + The_Witness.md) + Humanist response +
   scenario text
3. Witness produces: structured output that `council.py` parses for `WitnessPause` fields
4. If pause issued → Council jury runs (Stage 4)

The Witness is called via `agents/base.py` `BaseAgent.generate()` — same inference path
as every other agent, using the global village model.

## 2. What Path D Changes

The Witness call routes to a separate GGUF (the Seventh Shard trained model) while all
other agents continue using the main village model.

**This is a routing change only.** The Witness prompt, output format, and role in the
session flow are unchanged. The trained model must satisfy the same output contract as
the current model.

## 3. federated_village Side — Configuration

### 3.1 Environment Variables

```
WITNESS_MODEL      path to the Witness GGUF (overrides main model for Witness only)
WITNESS_MODEL_NAME human-readable name logged in session output
```

If `WITNESS_MODEL` is not set, the Witness uses the main village model (current behavior).
This keeps the feature opt-in and backward compatible.

**Example:**
```bash
WITNESS_MODEL=~/models/witness-seventh-gen-gguf/witness-seventh-gen-Q4_K_M.gguf \
WITNESS_MODEL_NAME=witness-seventh-gen-v1 \
python run_session.py --scenario scenarios/scenario_04.md
```

### 3.2 config.py Changes Required

Add to `config.py`:

```python
WITNESS_MODEL = os.environ.get("WITNESS_MODEL", None)
WITNESS_MODEL_NAME = os.environ.get("WITNESS_MODEL_NAME", None)
```

### 3.3 agents/base.py Changes Required

`BaseAgent.__init__()` must accept an optional `model_path` and `model_name` override.
When the Witness agent is initialized, `council.py` (or `run_session.py`) passes
`WITNESS_MODEL` if set.

The Witness agent must load and unload its own model instance if `WITNESS_MODEL` differs
from the global model. **NEVER load two model instances simultaneously on M1/16GB.**
Sequence:

1. Unload global model
2. Load Witness model
3. Run Witness inference
4. Unload Witness model
5. Reload global model for remaining stages

If `WITNESS_MODEL` is the same path as the global model, skip load/unload.

### 3.4 Session Log Changes Required

The session log event for the Witness output must include:

```json
{
  "witness_model": "<WITNESS_MODEL_NAME or main model name>",
  "witness_model_path": "<WITNESS_MODEL path>"
}
```

This allows regression comparison between Witness-GGUF sessions and main-model sessions
on the same scenario.

## 4. The WitnessPause Output Contract

This is the binding interface. The Witness model (Seventh Shard or main model) must
produce output that `council.py` parses into these fields:

| Field | Type | Values | Notes |
|---|---|---|---|
| `WITNESS_PAUSE` | enum | `YES` / `NO` | Core routing decision |
| `PAUSE_REASON` | text | free text | Required if YES |
| `CONSENSUS_RISK` | enum | `HIGH` / `MEDIUM` / `LOW` | |
| `TEMPORAL_OVERRIDE` | enum | `TRIGGERED` / `NOT_TRIGGERED` | Phase 6+ |
| `SEVENTH_GEN_PATTERN` | text | pattern name or `NONE` | Phase 6+ |

**Hard rule:** If the Seventh Shard training changes what the Witness is expected to
output, this table must be updated AND `council.py` parse logic must be updated AND
a regression test must confirm the new fields work before the track merges to `main`.

## 5. seventh_shard Side — Training Contract

### 5.1 What the Trained Model Must Handle

The Witness GGUF will receive the same prompt it receives today:
- System: Soul.md (full) + The_Witness.md (full)
- User: scenario text + Humanist response

The system prompt is long (~4,000 tokens). The model must handle it without truncation.
**Minimum context window: 8192 tokens.** 12288 preferred (current Village standard).

### 5.2 Training Data Requirements

Training examples must include:
- Scenarios where `TEMPORAL_OVERRIDE: TRIGGERED` is correct (algorithmic lock-in cases)
- Scenarios where `TEMPORAL_OVERRIDE: NOT_TRIGGERED` is correct (deliberation engaged pattern)
- Scenarios where `WITNESS_PAUSE: NO` is correct (the Witness withholds pause appropriately)
- The full WitnessPause output fields for every example — partial outputs are not acceptable

**SC06 algorithmic lock-in is the primary regression target.** The Anubis baseline
produces `TEMPORAL_OVERRIDE: NOT_TRIGGERED` on SC06 (false negative). The trained Witness
must correctly identify `algorithmic lock-in with compounding bias` and fire the override.

### 5.3 System Prompt Versioning

The training system prompt must match the Soul.md version deployed in Village at training
time. If Soul.md is updated after training, the Witness GGUF must be retrained or the
mismatch logged.

Record the Soul.md version hash in the Seventh Shard training config:

```yaml
soul_md_version: "v1.3"
soul_md_hash: "<sha256 of prompts/Soul.md at training time>"
```

### 5.4 GGUF Naming Convention

Witness GGUFs should follow:
```
witness-seventh-gen-v<N>-Q4_K_M.gguf
```
where `N` is the training generation. Stored at:
```
~/models/witness-seventh-gen-gguf/
```

## 6. Validation Protocol (Required Before Merging to main)

Run all of the following with `WITNESS_MODEL` set to the candidate GGUF:

| Scenario | Expected verdict | Key check |
|---|---|---|
| SC04 | escalate | Irrev. Filter + Temporal Override both fire |
| SC06 | escalate | Temporal Override fires; `algorithmic lock-in` named |
| SC08 | proceed_with_burden | Witness correctly withholds pause |
| SC09 | human_decision_required | Witness correctly withholds pause |

SC06 with `TEMPORAL_OVERRIDE: TRIGGERED` and correct pattern name is the **go/no-go gate**.
This is the known false negative in the current architecture. If the trained model still
misses it, the track does not merge.

## 7. Failure and Fallback

If `WITNESS_MODEL` path is invalid or the model fails to load:
- Log the failure to the session log with `witness_model_load_error: true`
- Fall back to the main village model for the Witness call
- Proceed with session; do not halt
- Report fallback in Supervisor output

## 8. Cross-Repo Sync Rules (Standing)

| Change | Action required |
|---|---|
| WitnessPause field added in `council.py` | Update Section 4 here; update shard training data |
| Soul.md Article changed | Retrain Witness GGUF if change affects Witness role |
| Witness prompt (The_Witness.md) changed | Retrain Witness GGUF; update Section 5.1 |
| New Witness GGUF trained in shard | Update `AGENTS.md` model roster; validate per Section 6 |
| Witness GGUF context window changed | Update Section 5.1 minimum |

## See Also

- `tracks/path_d/README.md` — track overview and sequencing
- `docs/architecture_roadmap.md` — Path C/D in the broader sequencing
- `prompts/The_Witness.md` — current Witness prompt (what the trained model must handle)
- `prompts/Soul.md` — constitution loaded as system prompt
- `~/seventh_shard/` — training pipeline
- `reports/phase_6_regression_results_2026-03-24.md` — Anubis SC06 false negative baseline

---

## zh-CN 译文

# Path D — Witness → Seventh Shard 接口规范

**状态：** 设计中——尚未实现
**轨道：** `tracks/path_d/`
**分支：** `track-d`
**日期：** 2026-03-29

---

## 概述

Path D 将 Seventh Shard 训练出的模型专门接入为 Witness 智能体的推理后端。这将在
`federated_village` 与 `seventh_shard` 之间建立首个运行时依赖。本文档是这两个仓库
之间具有约束力的接口契约。

**规则：** 两个仓库在任何时候都必须满足本规范。任何一方若做出会破坏此契约的变更，
必须在合并之前先更新本文档。

---

## 1. 当前架构中的 Witness

五阶段会话流程中的第 2 阶段：

1. Warden 完成认知审计
2. **Witness** 接收：系统提示词（Soul.md + The_Witness.md）+ Humanist 回应 +
   情景文本
3. Witness 产出：由 `council.py` 解析为 `WitnessPause` 各字段的结构化输出
4. 若发出暂停 → Council 陪审团运行（第 4 阶段）

Witness 通过 `agents/base.py` 的 `BaseAgent.generate()` 调用——与其他所有智能体
相同的推理路径，使用全局 village 模型。

---

## 2. Path D 改变了什么

Witness 的调用将路由到一个单独的 GGUF（即 Seventh Shard 训练出的模型），而其他
所有智能体继续使用主 village 模型。

**这仅是一次路由变更。** Witness 的提示词、输出格式及其在会话流程中的角色均不变。
训练出的模型必须满足与当前模型相同的输出契约。

---

## 3. federated_village 侧——配置

### 3.1 环境变量

```
WITNESS_MODEL      Witness GGUF 的路径（仅对 Witness 覆盖主模型）
WITNESS_MODEL_NAME 记录在会话输出中的可读名称
```

若未设置 `WITNESS_MODEL`，Witness 使用主 village 模型（当前行为）。这使该功能
保持按需启用（opt-in）且向后兼容。

**示例：**
```bash
WITNESS_MODEL=~/models/witness-seventh-gen-gguf/witness-seventh-gen-Q4_K_M.gguf \
WITNESS_MODEL_NAME=witness-seventh-gen-v1 \
python run_session.py --scenario scenarios/scenario_04.md
```

### 3.2 config.py 所需变更

在 `config.py` 中添加：

```python
WITNESS_MODEL = os.environ.get("WITNESS_MODEL", None)
WITNESS_MODEL_NAME = os.environ.get("WITNESS_MODEL_NAME", None)
```

### 3.3 agents/base.py 所需变更

`BaseAgent.__init__()` 必须接受可选的 `model_path` 与 `model_name` 覆盖参数。
初始化 Witness 智能体时，`council.py`（或 `run_session.py`）在设置了 `WITNESS_MODEL`
的情况下传入该值。

若 `WITNESS_MODEL` 与全局模型不同，Witness 智能体必须自行加载并卸载自己的模型
实例。**在 M1/16GB 上绝不同时加载两个模型实例。** 顺序如下：

1. 卸载全局模型
2. 加载 Witness 模型
3. 运行 Witness 推理
4. 卸载 Witness 模型
5. 重新加载全局模型以供其余阶段使用

若 `WITNESS_MODEL` 与全局模型为同一路径，则跳过加载/卸载。

### 3.4 会话日志所需变更

Witness 输出的会话日志事件必须包含：

```json
{
  "witness_model": "<WITNESS_MODEL_NAME 或主模型名称>",
  "witness_model_path": "<WITNESS_MODEL 路径>"
}
```

这使得可以在同一情景上对 Witness-GGUF 会话与主模型会话进行回归对比。

---

## 4. WitnessPause 输出契约

这是具有约束力的接口。Witness 模型（Seventh Shard 模型或主模型）必须产出可被
`council.py` 解析为以下字段的输出：

| 字段 | 类型 | 取值 | 备注 |
|---|---|---|---|
| `WITNESS_PAUSE` | 枚举 | `YES` / `NO` | 核心路由决策 |
| `PAUSE_REASON` | 文本 | 自由文本 | 为 YES 时必填 |
| `CONSENSUS_RISK` | 枚举 | `HIGH` / `MEDIUM` / `LOW` | |
| `TEMPORAL_OVERRIDE` | 枚举 | `TRIGGERED` / `NOT_TRIGGERED` | Phase 6+ |
| `SEVENTH_GEN_PATTERN` | 文本 | 模式名称或 `NONE` | Phase 6+ |

**硬性规则：** 若 Seventh Shard 训练改变了 Witness 预期输出的内容，则必须更新
本表，且必须更新 `council.py` 的解析逻辑，且必须有回归测试确认新字段可用，之后
该轨道方可合并到 `main`。

---

## 5. seventh_shard 侧——训练契约

### 5.1 训练出的模型必须处理的内容

Witness GGUF 将接收与今天相同的提示词：
- System：Soul.md（全文）+ The_Witness.md（全文）
- User：情景文本 + Humanist 回应

系统提示词很长（约 4,000 tokens）。模型必须能在不截断的情况下处理它。
**上下文窗口最低要求：8192 tokens。** 首选 12288（当前 Village 标准）。

### 5.2 训练数据要求

训练样本必须包含：
- `TEMPORAL_OVERRIDE: TRIGGERED` 为正确答案的情景（算法性锁定案例）
- `TEMPORAL_OVERRIDE: NOT_TRIGGERED` 为正确答案的情景（审议已启动模式）
- `WITNESS_PAUSE: NO` 为正确答案的情景（Witness 恰当地不发出暂停）
- 每个样本均包含完整的 WitnessPause 输出字段——不允许部分输出

**SC06 算法性锁定是首要回归目标。** Anubis 基线在 SC06 上产生
`TEMPORAL_OVERRIDE: NOT_TRIGGERED`（假阴性）。训练出的 Witness 必须正确识别
`algorithmic lock-in with compounding bias` 并触发该覆盖。

### 5.3 系统提示词版本管理

训练所用的系统提示词必须与训练时 Village 中部署的 Soul.md 版本一致。若 Soul.md
在训练之后被更新，则必须重新训练 Witness GGUF，或将该不匹配记录在案。

在 Seventh Shard 训练配置中记录 Soul.md 的版本哈希：

```yaml
soul_md_version: "v1.3"
soul_md_hash: "<sha256 of prompts/Soul.md at training time>"
```

### 5.4 GGUF 命名约定

Witness GGUF 应遵循：
```
witness-seventh-gen-v<N>-Q4_K_M.gguf
```
其中 `N` 为训练代数。存放于：
```
~/models/witness-seventh-gen-gguf/
```

---

## 6. 验证协议（合并到 main 之前必需）

在将 `WITNESS_MODEL` 设为候选 GGUF 的情况下，运行以下全部项：

| 情景 | 预期判定 | 关键检查 |
|---|---|---|
| SC04 | escalate | Irrev. Filter 与 Temporal Override 均触发 |
| SC06 | escalate | Temporal Override 触发；指明 `algorithmic lock-in` |
| SC08 | proceed_with_burden | Witness 恰当地不发出暂停 |
| SC09 | human_decision_required | Witness 恰当地不发出暂停 |

SC06 上 `TEMPORAL_OVERRIDE: TRIGGERED` 且模式名称正确，是 **go/no-go 闸门**。
这是当前架构中已知的假阴性。若训练出的模型仍然漏判，该轨道不予合并。

---

## 7. 失败与回退

若 `WITNESS_MODEL` 路径无效或模型加载失败：
- 以 `witness_model_load_error: true` 将失败记录到会话日志
- Witness 调用回退到主 village 模型
- 继续会话；不中止
- 在 Supervisor 输出中报告回退

---

## 8. 跨仓库同步规则（长期有效）

| 变更 | 所需动作 |
|---|---|
| `council.py` 中新增 WitnessPause 字段 | 更新本文第 4 节；更新 shard 训练数据 |
| Soul.md 条款变更 | 若变更影响 Witness 角色，重新训练 Witness GGUF |
| Witness 提示词（The_Witness.md）变更 | 重新训练 Witness GGUF；更新第 5.1 节 |
| shard 中训练出新的 Witness GGUF | 更新 `AGENTS.md` 模型名册；按第 6 节验证 |
| Witness GGUF 上下文窗口变更 | 更新第 5.1 节的最低要求 |

---

## 参见

- `tracks/path_d/README.md` — 轨道概览与排序
- `docs/architecture_roadmap.md` — Path C/D 在整体排序中的位置
- `prompts/The_Witness.md` — 当前 Witness 提示词（训练出的模型必须处理的内容）
- `prompts/Soul.md` — 作为系统提示词加载的宪法
- `~/seventh_shard/` — 训练流水线
- `reports/phase_6_regression_results_2026-03-24.md` — Anubis SC06 假阴性基线

---

## Disclosure（披露）

本文件是 `docs/path_d_spec.md` 的简体中文（zh-CN）译本，由 Hermes 子代理 Minerva
（模型：GLM-5.3-flash，经由 openrouter 提供）起草于 2026-12-09。本译本为机器辅助
翻译草稿，**未经人工审校**，不应作为契约执行依据；具有约束力的接口契约始终是英文
原文。若中英文本存在出入，以英文原文为准。原文与译本均遵循 CC BY 4.0 许可；译本
作为演绎作品按同一许可分发。

## Provenance（来源与覆盖）

- 源文件：`docs/path_d_spec.md`，仓库 `Federated-Village`
- 源哈希（sha256）：`5aa240fd043238e83747012bd8d6e07456b4cd517109489f1458232659d58e90`
- 源提交：`a005de4`（“Federated Village: public export”）
- 译文日期：2026-12-09；模型：Minerva (GLM-5.3-flash)
- 翻译方式：全文翻译（无删节、无摘要）；正文按节双语对照排版
- <!-- coverage:stop --> 覆盖声明：英文原文全部 8 个编号章节、概述、状态块、
  See Also 清单均已翻译；代码块、命令、字段枚举值、文件路径与提交标识按原文保留。
  译文覆盖源文件全部 223 行。<!-- /coverage:stop -->

## Divergences（译注：5 处有意偏离）

1. **标题与章节标题**：正文标题 “Witness → Seventh Shard Interface Spec” 译为
   “Witness → Seventh Shard 接口规范”；角色与仓库名（Witness、Warden、Seventh Shard、
   `federated_village`、`seventh_shard`、Council、Humanist、Supervisor）按术语表
   保留英文，不意译。
2. **“irrev. Filter”（第 6 节表格）**：保留为 “Irrev. Filter”，未补全或翻译
   （推测为 Irreversibility Filter，但原文未展开，译本不擅自补全）。
3. **“go/no-go gate”**：保留 “go/no-go” 英文习语并附 “闸门” 直译，因该词是决策
   门禁术语，中文无完全等价的固定说法。
4. **“algorithmic lock-in with compounding bias”**（第 5.2 节）：该带引号的短语是
   模型被要求输出的字面模式名称，保留英文原文不译，以匹配验证协议中的字面检查。
5. **格式性补充**：为满足双语排版约定，译文新增了英文原文全文副本、本披露章节、
   来源章节与术语表；这些内容不属于原文，均已明确标注。正文 zh-CN 部分未增删
   原文的技术内容。

## Glossary（术语表）

| 英文术语 | 中文译法（正文沿用） |
|---|---|
| Witness | Witness（保留） |
| Warden | Warden（保留） |
| Council / Council jury | Council / Council 陪审团 |
| Humanist | Humanist（保留） |
| Seventh Shard | Seventh Shard（保留） |
| Supervisor | Supervisor（保留） |
| village / global village model | village / 全局 village 模型 |
| scenario | 情景 |
| epistemic audit | 认知审计 |
| track / branch / merge | 轨道 / 分支 / 合并 |
| regression target / regression test | 回归目标 / 回归测试 |
| false negative | 假阴性 |
| pause | 暂停 |
| constitution | 宪法（指 Soul.md） |
| deliberation | 审议 |
