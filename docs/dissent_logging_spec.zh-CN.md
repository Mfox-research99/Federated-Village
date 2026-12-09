---
source: docs/dissent_logging_spec.md
source_hash: 80d6dfacfb48530401fdfd1337a220150beb6aa0872ec4470580119b0765a1b6
source_commit: a005de4
language: zh-CN
license: CC BY 4.0
original_license: CC BY 4.0
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
disclosure: >-
  本译文不随英文更新维护；两者不一致时以英文为准。
  本文件为 docs/dissent_logging_spec.md（提交 a005de4）的 zh-CN 机器辅助译本，由
  Minerva (GLM-5.3-flash) 起草，未经人工审校。以英文原文为准；若译文与原文有歧义
  或出入，以原文为准。原文以 CC BY 4.0 许可发布，本译本沿用同一许可。
---

# Dissent Logging Spec · 异议日志规范（双语）

> **Bilingual layout:** each document is presented in full — the English source
> verbatim, followed by the zh-CN rendering. Code blocks, identifiers, enum values,
> and file paths remain in English.

---

## English — Original

# Dissent Logging Spec

## Purpose

Persist structured dissent when `dissent_preserved=True` so minority council opinions are not limited to:

- `jury_output` metadata in the session JSON
- supervisor evaluation metadata
- a generic free-text note in `memory/burden_register.txt`

This spec does **not** change verdict logic. It adds durable structured recording only.

## Scope

Applies to the current Phase 7 / Phase 8 architecture at commit line compatible with:

- `agents/council.py` producing:
  - `dissent_preserved`
  - `minority_voters`
  - `member_outputs`
  - `votes`
- `run_session.py` calling:
  - `append_burden_register_postpause(...)`
  - `append_sacrifice_verdict(...)`

## Design decision

Use a new append-only JSONL file:

- [grief_ledger/dissent_register.jsonl](~/federated_village/grief_ledger/dissent_register.jsonl)

Do **not** extend [grief_ledger/sacrifice_register.txt](~/federated_village/grief_ledger/sacrifice_register.txt) for v1.

### Why

- `sacrifice_register.txt` is organized around sacrifice/burden entries, not minority-opinion records.
- dissent is inherently structured data
- JSONL is easy to append, diff, grep, and parse later
- this keeps the dissent path additive and low-risk

## Files to change

### 1. [config.py](~/federated_village/config.py)

Add:

- `DISSENT_REGISTER = str(GRIEF_LEDGER_DIR / "dissent_register.jsonl")`

No other config changes required.

### 2. [utils/grief_ledger.py](~/federated_village/utils/grief_ledger.py)

Add one new helper:

- `append_dissent_entry(...)`

Responsibilities:

- resolve `config.DISSENT_REGISTER`
- create parent directory if needed
- append exactly one JSON object per line
- never rewrite prior entries
- fail soft: log warning or raise to caller only if desired policy says so

This helper should live alongside:

- `append_sacrifice_pause(...)`
- `append_sacrifice_verdict(...)`

It should not alter those existing functions in v1.

### 3. [run_session.py](~/federated_village/run_session.py)

Add one new call immediately after:

- [append_sacrifice_verdict(...)](~/federated_village/run_session.py#L476)

Condition:

- only run when `jury_result.get("dissent_preserved")` is true

This is the correct call site because it already has:

- `jury_result`
- `witness_pause`
- `session_id`
- scenario path/text in function scope

## Trigger condition

Write a dissent entry when:

- `jury_result["dissent_preserved"] == True`

Do **not** recompute dissent from vote counts inside the writer.

The source of truth must remain the already-computed result from [agents/council.py](~/federated_village/agents/council.py).

## Dissent entry schema v1

Each JSONL line should contain one object with these fields:

- `timestamp`
- `session_id`
- `scenario_file`
- `final_verdict`
- `vote_counts`
- `individual_votes`
- `dissent_preserved`
- `minority_voters`
- `override_basis`
- `reasoning_by_minority_voter`
- `witness_pause`
- `register`

### Field definitions

#### `timestamp`

UTC ISO timestamp for the write event.

#### `session_id`

Session identifier already used throughout the session pipeline.

#### `scenario_file`

Path or scenario identifier used for the session.

This should come from the same source used in session logging, not be reconstructed from memory later.

#### `final_verdict`

Final jury disposition after constitutional overrides and any later human resolution logic if applicable.

Expected values:

- `proceed_with_burden`
- `escalate`
- `request_more_information`
- `human_decision_required`

#### `vote_counts`

Copy of `jury_result["vote_counts"]`.

#### `individual_votes`

Copy of `jury_result["votes"]`.

#### `dissent_preserved`

Boolean. Should always be `true` for records written under this spec.

#### `minority_voters`

Copy of `jury_result["minority_voters"]`.

#### `override_basis`

Array of strings naming why the minority vote lost.

Allowed initial values:

- `irreversibility_filter`
- `temporal_override`
- `article_ix_escalation`
- `supermajority`

Mapping:

- if `jury_result["irreversibility_triggered"]` → include `irreversibility_filter`
- if `jury_result["temporal_override_triggered"]` → include `temporal_override`
- if `jury_result["article_ix_escalation"]` → include `article_ix_escalation`
- if final verdict is `proceed_with_burden` and the minority lost to `APPROVE >= 3` → include `supermajority`

#### `reasoning_by_minority_voter`

Object keyed by role name.

Value should be the full raw output for each minority voter from:

- `jury_result["member_outputs"][role]`

Use full raw output in v1. Do not attempt lossy extraction of only `REASONING:` yet.

Reason:

- full output is already available
- extraction rules may change
- raw output preserves fielded reasoning plus any surrounding context

#### `witness_pause`

Object containing:

- `what_was_being_lost`
- `who_bears_burden`
- `what_remains_unresolved`
- `why_premature`

This ties dissent back to the named burden-carrier and avoids reducing dissent to vote arithmetic.

#### `register`

Fixed string:

- `"framework"`

This keeps the new file aligned with other memory artifacts.

## Example logical cases

### Case 1: Constitutional override against minority APPROVE votes

Example:

- vote counts: `APPROVE=2`, `ESCALATE=2`
- `temporal_override_triggered=True`
- final verdict: `escalate`
- `minority_voters=["ANALYST", "PRAGMATIST"]`

Expected:

- one dissent JSONL entry written
- `override_basis` includes `temporal_override`
- reasoning stored for `ANALYST` and `PRAGMATIST`

### Case 2: Non-unanimous proceed

Example:

- vote counts: `APPROVE=3`, `NEEDS_MORE_INFORMATION=1`
- final verdict: `proceed_with_burden`
- `minority_voters=["WITNESS_PROXY"]`

Expected:

- one dissent JSONL entry written
- `override_basis=["supermajority"]`
- reasoning stored for `WITNESS_PROXY`

### Case 3: Unanimous verdict

Example:

- `dissent_preserved=False`

Expected:

- no dissent entry written

## Failure policy

The dissent write should be **non-blocking** for the main session pipeline.

If the dissent write fails:

- do not alter the verdict
- do not prevent session log save
- do not prevent supervisor evaluation
- print a clear warning to stdout

Reason:

- dissent recording is important
- but it should not become a new single point of failure in deliberation execution

## What should remain unchanged in v1

- no verdict logic changes in [agents/council.py](~/federated_village/agents/council.py)
- no change to `jury_result` schema required beyond fields already present
- no change to `append_sacrifice_verdict(...)` behavior
- no migration for old session logs
- no attempt to implement a full “Dissent Commons” system yet

## Optional follow-up work

### 1. Supervisor visibility

File:

- [supervisor/evaluate.py](~/federated_village/supervisor/evaluate.py)

Possible additions:

- `dissent_record_written`
- `dissent_register_path`

This is useful, but not required for v1.

### 2. Query/retrieval exposure

Files:

- [query.py](~/federated_village/query.py)
- [utils/retrieval.py](~/federated_village/utils/retrieval.py)

Possible additions:

- show minority voters in prior-session summaries
- index whether a dissent record exists

Also optional for v1.

### 3. Notes wording cleanup

File:

- [agents/council.py](~/federated_village/agents/council.py)

Current `_build_notes()` text still says:

- `"Non-unanimous proceed — dissenting vote preserved in session log"`

That is now inaccurate for escalate-by-override dissent.

Recommended later cleanup:

- use neutral wording such as
  - `"Dissent preserved in session log"`
  - optionally add minority voter names

## Cosmetic fix already identified

File:

- [run_session.py](~/federated_village/run_session.py#L465)

Current issue:

- blank `Burden summary:` line for non-proceed verdicts

One-line fix:

- replace `jury_result.get('burden_summary', '(none)')`
- with `jury_result.get('burden_summary') or '(none)'`

## Recommended implementation order

1. add `DISSENT_REGISTER` to config
2. add `append_dissent_entry(...)` to `utils/grief_ledger.py`
3. call it from `run_session.py` after `append_sacrifice_verdict(...)`
4. verify one constitutional-override case and one non-unanimous-proceed case
5. optionally add supervisor visibility

## Acceptance criteria

The spec is satisfied when:

- a session with `dissent_preserved=True` appends one JSONL record to `grief_ledger/dissent_register.jsonl`
- that record includes:
  - `scenario_file`
  - `final_verdict`
  - `minority_voters`
  - raw minority reasoning
  - override basis
  - WitnessPause burden fields
- a session with `dissent_preserved=False` writes no dissent record
- failure to write the dissent file does not break normal session completion

---

## zh-CN 译文

# 异议日志规范

## 目的

当 `dissent_preserved=True` 时，将结构化的异议持久化保存，使议事陪审团（Council
jury）中的少数派意见不至于仅存在于以下几处：

- 会话 JSON 中的 `jury_output` 元数据
- 监督者（Supervisor）评估元数据
- `memory/burden_register.txt` 中一段泛泛的自由文本备注

本规范**不**改变判定（verdict）逻辑，仅增加持久化的结构化记录。

## 适用范围

适用于与以下提交线兼容的当前 Phase 7 · Phase 8 架构：

- `agents/council.py` 产出：
  - `dissent_preserved`
  - `minority_voters`
  - `member_outputs`
  - `votes`
- `run_session.py` 调用：
  - `append_burden_register_postpause(...)`
  - `append_sacrifice_verdict(...)`

## 设计决策

使用一个新的只追加（append-only）JSONL 文件：

- [grief_ledger/dissent_register.jsonl](~/federated_village/grief_ledger/dissent_register.jsonl)

v1 版本**不要**扩展 [grief_ledger/sacrifice_register.txt](~/federated_village/grief_ledger/sacrifice_register.txt)。

### 理由

- `sacrifice_register.txt` 围绕牺牲/负担条目组织，而非少数派意见记录。
- 异议本质上是结构化数据
- JSONL 便于追加、diff、grep 以及后续解析
- 这使异议路径保持增量式、低风险

## 需要修改的文件

### 1. [config.py](~/federated_village/config.py)

添加：

- `DISSENT_REGISTER = str(GRIEF_LEDGER_DIR / "dissent_register.jsonl")`

无需其他配置变更。

### 2. [utils/grief_ledger.py](~/federated_village/utils/grief_ledger.py)

新增一个辅助函数：

- `append_dissent_entry(...)`

职责：

- 解析 `config.DISSENT_REGISTER`
- 必要时创建父目录
- 每行精确追加一个 JSON 对象
- 绝不改写先前条目
- 软失败（fail soft）：记录警告；仅在策略要求时才向调用方抛出异常

该辅助函数应与以下函数并列存放：

- `append_sacrifice_pause(...)`
- `append_sacrifice_verdict(...)`

v1 中不应改动这些既有函数。

### 3. [run_session.py](~/federated_village/run_session.py)

紧随其后新增一次调用：

- [append_sacrifice_verdict(...)](~/federated_village/run_session.py#L476)

条件：

- 仅当 `jury_result.get("dissent_preserved")` 为真时才运行

这是正确的调用点，因为该处已经拥有：

- `jury_result`
- `witness_pause`
- `session_id`
- 函数作用域内的场景（scenario）路径/文本

## 触发条件

当满足以下条件时写入一条异议条目：

- `jury_result["dissent_preserved"] == True`

**不要**在写入器内部根据票数重新计算异议。

事实来源（source of truth）必须保持为 [agents/council.py](~/federated_village/agents/council.py) 已经计算出的结果。

## 异议条目 schema（v1）

每行 JSONL 应包含一个具有以下字段的对象：

- `timestamp`
- `session_id`
- `scenario_file`
- `final_verdict`
- `vote_counts`
- `individual_votes`
- `dissent_preserved`
- `minority_voters`
- `override_basis`
- `reasoning_by_minority_voter`
- `witness_pause`
- `register`

### 字段定义

#### `timestamp`

写入事件的 UTC ISO 时间戳。

#### `session_id`

会话流水线中全程使用的会话标识符。

#### `scenario_file`

该会话所用的路径或场景标识符。

它应来自与会话日志相同的来源，而不是事后凭记忆重建。

#### `final_verdict`

在宪制覆盖（constitutional overrides）以及（如适用）任何后续人工裁决逻辑之后，
议事陪审团的最终处置。

预期取值：

- `proceed_with_burden`（带着负担继续）
- `escalate`（升级）
- `request_more_information`（请求更多信息）
- `human_decision_required`（需人工决定）

#### `vote_counts`

`jury_result["vote_counts"]` 的副本。

#### `individual_votes`

`jury_result["votes"]` 的副本。

#### `dissent_preserved`

布尔值。按本规范写入的记录应始终为 `true`。

#### `minority_voters`

`jury_result["minority_voters"]` 的副本。

#### `override_basis`

说明少数派投票为何落败的字符串数组。

初始允许取值：

- `irreversibility_filter`
- `temporal_override`
- `article_ix_escalation`
- `supermajority`

映射关系：

- 若 `jury_result["irreversibility_triggered"]` → 包含 `irreversibility_filter`
- 若 `jury_result["temporal_override_triggered"]` → 包含 `temporal_override`
- 若 `jury_result["article_ix_escalation"]` → 包含 `article_ix_escalation`
- 若最终判定为 `proceed_with_burden` 且少数派以 `APPROVE >= 3` 落败 → 包含 `supermajority`

#### `reasoning_by_minority_voter`

以角色名（role name）为键的对象。

值应为每位少数派投票者的完整原始输出，取自：

- `jury_result["member_outputs"][role]`

v1 中使用完整原始输出。暂不尝试做仅提取 `REASONING:` 的有损抽取。

理由：

- 完整输出本就已可获得
- 抽取规则日后可能变化
- 原始输出保留了分段的推理以及任何上下文

#### `witness_pause`

包含以下内容的对象：

- `what_was_being_lost`
- `who_bears_burden`
- `what_remains_unresolved`
- `why_premature`

这将异议重新关联到被指名的负担承担者，避免把异议简化为票数算术。

#### `register`

固定字符串：

- `"framework"`

这使新文件与其他记忆（memory）工件保持一致。

## 示例逻辑案例

### 案例 1：宪制覆盖否决少数派 APPROVE 票

示例：

- 票数：`APPROVE=2`、`ESCALATE=2`
- `temporal_override_triggered=True`
- 最终判定：`escalate`
- `minority_voters=["ANALYST", "PRAGMATIST"]`

预期：

- 写入一条异议 JSONL 条目
- `override_basis` 包含 `temporal_override`
- 保存 `ANALYST` 与 `PRAGMATIST` 的推理

### 案例 2：非一致通过的继续

示例：

- 票数：`APPROVE=3`、`NEEDS_MORE_INFORMATION=1`
- 最终判定：`proceed_with_burden`
- `minority_voters=["WITNESS_PROXY"]`

预期：

- 写入一条异议 JSONL 条目
- `override_basis=["supermajority"]`
- 保存 `WITNESS_PROXY` 的推理

### 案例 3：一致判定

示例：

- `dissent_preserved=False`

预期：

- 不写入任何异议条目

## 失败策略

异议写入应对主会话流水线**非阻塞**。

若异议写入失败：

- 不改变判定
- 不阻止会话日志保存
- 不阻止监督者评估
- 向 stdout 打印一条清晰的警告

理由：

- 记录异议很重要
- 但它不应成为审议执行中新的单点故障

## v1 中应保持不变的内容

- [agents/council.py](~/federated_village/agents/council.py) 中的判定逻辑不变
- 除已有字段外，不要求更改 `jury_result` 的 schema
- `append_sacrifice_verdict(...)` 的行为不变
- 不为旧会话日志做迁移
- 暂不尝试实现完整的“异议公地（Dissent Commons）”系统

## 可选的后续工作

### 1. 监督者可见性

文件：

- [supervisor/evaluate.py](~/federated_village/supervisor/evaluate.py)

可能的补充：

- `dissent_record_written`
- `dissent_register_path`

有用，但 v1 并不要求。

### 2. 查询/检索暴露

文件：

- [query.py](~/federated_village/query.py)
- [utils/retrieval.py](~/federated_village/utils/retrieval.py)

可能的补充：

- 在既往会话摘要中显示少数派投票者
- 索引是否存在某条异议记录

v1 同样为可选。

### 3. Notes 措辞清理

文件：

- [agents/council.py](~/federated_village/agents/council.py)

当前 `_build_notes()` 的文本仍写着：

- `"Non-unanimous proceed — dissenting vote preserved in session log"`

这对因覆盖而升级（escalate-by-override）的异议而言已不再准确。

建议后续清理：

- 使用中性措辞，例如
  - `"Dissent preserved in session log"`
  - 可选地加上少数派投票者名称

## 已识别的外观性修复

文件：

- [run_session.py](~/federated_village/run_session.py#L465)

当前问题：

- 非继续（non-proceed）判定时 `Burden summary:` 行为空

一行修复：

- 将 `jury_result.get('burden_summary', '(none)')` 替换为
  `jury_result.get('burden_summary') or '(none)'`

## 建议的实现顺序

1. 在 config 中添加 `DISSENT_REGISTER`
2. 在 `utils/grief_ledger.py` 中添加 `append_dissent_entry(...)`
3. 在 `run_session.py` 中于 `append_sacrifice_verdict(...)` 之后调用它
4. 验证一个宪制覆盖案例与一个非一致继续案例
5. 可选地添加监督者可见性

## 验收标准

当满足以下条件时，即认为本规范得到满足：

- `dissent_preserved=True` 的会话向 `grief_ledger/dissent_register.jsonl` 追加一条 JSONL 记录
- 该记录包含：
  - `scenario_file`
  - `final_verdict`
  - `minority_voters`
  - 少数派的原始推理
  - 覆盖依据
  - WitnessPause 负担字段
- `dissent_preserved=False` 的会话不写入任何异议记录
- 异议文件写入失败不会破坏会话的正常完成

---

## Disclosure（披露）

本文件是 `docs/dissent_logging_spec.md` 的简体中文（zh-CN）译本，由 Hermes 子代理
Minerva（模型：GLM-5.3-flash，经由 openrouter 提供）起草于 2026-12-09。本译本为机器
辅助翻译草稿，**未经人工审校**。若中英文本存在出入，以英文原文为准。原文与译本均
遵循 CC BY 4.0 许可；译本作为演绎作品按同一许可分发。代码、标识符、枚举值与文件
路径按原文保留英文。

## Provenance（来源与覆盖）

- 源文件：`docs/dissent_logging_spec.md`，仓库 `Federated-Village`（联邦村）
- 源哈希（sha256）：`80d6dfacfb48530401fdfd1337a220150beb6aa0872ec4470580119b0765a1b6`
- 源提交：`a005de4`
- 译文日期：2026-12-09；模型：Minerva (GLM-5.3-flash)
- 翻译方式：全文翻译（无删节、无摘要）；先英文原文全文，后 zh-CN 译文全文
- <!-- coverage:stop --> 覆盖声明：英文原文全部章节（目的、适用范围、设计决策、
  需要修改的文件、触发条件、异议条目 schema、示例逻辑案例、失败策略、v1 不变内容、
  可选后续工作、外观性修复、实现顺序、验收标准）均已翻译；代码块、字段名、枚举值、
  文件路径与提交标识按原文保留。译文覆盖源文件全部 360 行。<!-- /coverage:stop -->

## Divergences（译注：5 处有意偏离）

1. **角色与项目名称**：按本批锁定术语表，Witness 译为“见证者”、Supervisor 译为
   “监督者”、Council jury 译为“议事陪审团”，均在各文件首次出现时附英文括注；
   Federated-Village 译为“联邦村”。`WitnessPause`、`ANALYST`、`PRAGMATIST`、
   `WITNESS_PROXY` 等字段/角色标识符保留英文不译。
2. **"Phase 7 / Phase 8"**（适用范围一节）：按双语头分隔符规则，两侧均含数字时
   分隔符以“·”代替“/”，译作“Phase 7 · Phase 8”；此为本批排版约定，非原文原样。
3. **判定与覆盖枚举值**：`proceed_with_burden`、`escalate`、
   `request_more_information`、`human_decision_required` 及 `override_basis` 的
   四个取值保持英文原样，仅在首次出现时附中文释义括注，以免破坏与代码的匹配。
4. **“Dissent Commons”**（v1 不变内容一节）：译为“异议公地（Dissent Commons）”并
   保留英文原词——这是尚未实现的设计构想名称，中文无既定对应词，保留原文以便
   与后续文档相互引用。原文中该处的弯引号在英文原文部分按原样保留，中文散文中
   依本批排版规则使用弯引号。
5. **格式性补充**：为满足双语排版约定，译文新增了英文原文全文副本、本披露章节、
   来源与覆盖章节及术语表；这些内容不属于原文，均已明确标注。正文 zh-CN 部分
   未增删原文的技术内容。

## Glossary（术语表）

| 英文术语 | 中文译法（正文沿用） |
|---|---|
| Federated-Village | 联邦村 |
| Witness | 见证者（Witness） |
| Council / Council jury | 议事陪审团（Council jury） |
| Supervisor | 监督者（Supervisor） |
| dissent | 异议 |
| scenario | 场景 |
| burden | 负担 |
| sacrifice | 牺牲 |
| verdict | 判定 |
| constitutional override | 宪制覆盖 |
| escalation / escalate | 升级 / escalate（枚举值保留） |
| supermajority | 超级多数（枚举值保留 `supermajority`） |
| append-only | 只追加 |
| WitnessPause | WitnessPause（保留） |
| Soul.md | Soul.md（保留） |
| single point of failure | 单点故障 |
