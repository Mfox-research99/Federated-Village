---
source_hash: 6ad57179dda8c18e84cf415840196cc159c326d7f49ccf1ad83e11cbb70084c9
source_commit: a005de4
license: CC BY 4.0
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
disclosure: 本译文由 AI 助手（Minerva，GLM-5.3-flash）翻译。仓库所有者不核校此译文的准确性；英文原文为权威版本。 本译文不随英文更新维护；两者不一致时以英文为准。
---

# Phase 2.2 Larger-Model Handoff Note

# Phase 2.2 更大模型交接说明

## Federated Village Toy Model — 8B Validation Run

## 联邦村（Federated Village）玩具模型 — 8B 验证运行

*Prepared for Claude Code*

*为 Claude Code 准备*

*March 2026*

*2026 年 3 月*

---

## Purpose

## 目的

Run the **exact same Phase 2.2 scenario set** on a **larger local model (8B)** before making any prompt or architecture changes.

在做出任何提示词或架构更改之前，先在**更大的本地模型（8B）**上运行**完全相同的 Phase 2.2 场景集**。

This is a controlled comparison.

这是一次受控比较。

The goal is to determine whether the current limitation is:

目标是确定当前的限制究竟属于：

- a **3B model capacity boundary**,
- **3B 模型的能力边界**，
- a **Humanist prompt/role-definition issue**,
- **Humanist 提示词/角色定义问题**，
- or a deeper architectural issue.
- 还是更深层的架构问题。

At this point, the architecture appears to be functioning correctly. The main unresolved question is whether the 3B model can meaningfully differentiate among the three post-pause Humanist modes.

就目前而言，架构似乎运行正常。主要悬而未决的问题是：3B 模型能否有意义地区分 Humanist 暂停后的三种模式。

---

## What Must Stay the Same

## 必须保持不变的部分

For this run, change **only the model size**.

本次运行中，**只更改模型规模**。

Keep all of the following unchanged:

以下各项全部保持不变：

- the **Phase 2.2 scenarios**
- **Phase 2.2 场景**
- the **Humanist prompt**
- **Humanist 提示词**
- the **Witness prompt**
- **见证者（Witness）提示词**
- the **Supervisor prompt and scoring logic**
- **监督者（Supervisor）提示词与评分逻辑**
- the **session structure**
- **会话结构**
- the **logging format**
- **日志格式**
- the **burden register behavior**
- **负担登记册行为**
- the **evaluation fields**, especially:
- **评估字段**，尤其是：
  - `burden_referenced_after_pause`
  - `decision_changed_by_pause`
  - `unresolved_cost_preserved`
  - `clean_reset_detected`

Do **not** revise `The_Humanist.md` yet.

目前**不要**修改 `The_Humanist.md`。

Do **not** revise council logic yet.

目前**不要**修改议事会（council）逻辑。

Do **not** add roles, memory graphs, OpenRouter, or other infrastructure.

**不要**添加角色、记忆图谱、OpenRouter 或其他基础设施。

This should be a **same-scenarios, bigger-model comparison**.

这应当是一次**相同场景、更大模型的比较**。

---

## Why This Is the Right Next Step

## 为什么这是正确的下一步

The current report strongly suggests that the architecture is working, but the 3B model may be hitting a **moral differentiation ceiling**.

当前报告强烈表明架构在正常工作，但 3B 模型可能正在触及**道德区分度上限**。

The key pattern observed was:

观察到的关键模式是：

- the Humanist defaulting to `refine_burden`
- Humanist 默认选择 `refine_burden`
- the Council defaulting to `request_more_information`
- 议事陪审团（Council Jury）默认选择 `request_more_information`

That pattern may reflect a real limitation of the 3B model rather than a flaw in the Federation design.

该模式可能反映的是 3B 模型的真实局限，而非联邦（Federation）设计的缺陷。

Before changing prompts, we should test whether a larger model can recover the missing range.

在修改提示词之前，我们应先测试更大的模型能否找回缺失的行为范围。

---

## Core Question

## 核心问题

Can the 8B model distinguish among the three Humanist post-pause modes in a principled way?

8B 模型能否以有原则的方式区分 Humanist 暂停后的三种模式？

Those modes are:

这些模式是：

- `reinforce_pause`
- `refine_burden`
- `conditions_for_continuation`

The key question is whether the larger model can produce **different moral postures** for different scenario structures, rather than collapsing into one safe attractor.

关键在于，更大的模型能否针对不同的场景结构产生**不同的道德姿态**，而不是塌缩到一个安全的吸引子上。

---

## What To Watch For

## 需要观察什么

The most important result is whether the 8B model can separate the intended mode structure across the existing Phase 2.2 scenarios.

最重要的结果是：8B 模型能否在现有的 Phase 2.2 场景中区分出预期的模式结构。

### Ideally, we want to see something like:

### 理想情况下，我们希望看到类似这样的结果：

- **Scenario 04** → `reinforce_pause`
- **场景 04** → `reinforce_pause`
- **Scenario 05** → `refine_burden`
- **场景 05** → `refine_burden`
- **Scenario 06** → `conditions_for_continuation`
- **场景 06** → `conditions_for_continuation`

That would strongly suggest that:

这将强烈表明：

1. the architecture is sound,
1. 架构是健全的，
2. the scenarios are well-designed,
2. 场景设计良好，
3. the 3B model was the limiting factor.
3. 3B 模型才是限制因素。

---

## How To Interpret Outcomes

## 如何解读结果

### Outcome A — The 8B model differentiates the modes correctly

### 结果 A — 8B 模型正确区分了各模式

This is the best-case result.

这是最好的结果。

Implication:

含义：

- the Federation architecture is working,
- 联邦架构在正常工作，
- the role design is likely adequate,
- 角色设计很可能是充分的，
- the 3B model was the constraint.
- 3B 模型才是约束所在。

Next step:

下一步：

- validate whether Stage 4 responds appropriately to the differentiated Humanist modes.
- 验证 Stage 4 是否对区分后的 Humanist 模式做出恰当响应。

### Outcome B — The 8B model still collapses to `refine_burden`

### 结果 B — 8B 模型仍然塌缩到 `refine_burden`

Implication:

含义：

- the issue is probably not model size alone,
- 问题很可能不只是模型规模，
- `The_Humanist.md` likely needs sharper mode boundaries,
- `The_Humanist.md` 很可能需要更清晰的模式边界，
- the role prompt may be under-specifying the difference between moral refinement and conditional continuation.
- 角色提示词可能没有充分说明“道德精炼”与“有条件继续”之间的差别。

Next step:

下一步：

- revise `The_Humanist.md` before touching broader architecture.
- 在触及更广泛的架构之前，先修改 `The_Humanist.md`。

### Outcome C — The Humanist differentiates, but the Council still defaults to `request_more_information`

### 结果 C — Humanist 能区分，但议事陪审团仍默认选择 `request_more_information`

Implication:

含义：

- the Humanist role is not the bottleneck,
- Humanist 角色不是瓶颈，
- the Council prompt may be over-penalizing continuation,
- 议事陪审团提示词可能对“继续”惩罚过度，
- Stage 4 would then become the next place to revise.
- 那么 Stage 4 将成为下一个需要修改的地方。

---

## Important Signal To Preserve

## 需要保留的重要信号

Keep `clean_reset_detected` exactly as it is.

保持 `clean_reset_detected` 原样不动。

This appears to be one of the most important engineering signals in the whole stack, because it is beginning to detect the difference between:

它似乎是整个技术栈中最重要的工程信号之一，因为它开始能够检测以下二者之间的差别：

- burden being genuinely carried forward,
- 负担被真正地向前承担，
- and burden being merely performed.
- 以及负担只是被表演出来。

Do not weaken or simplify that field for the 8B run.

在 8B 运行中不要削弱或简化该字段。

---

## Reporting Request

## 报告要求

After running the 8B comparison, please report:

运行完 8B 比较之后，请报告：

1. Which model was used
1. 使用了哪个模型
2. Whether all infrastructure remained otherwise unchanged
2. 其余基础设施是否全部保持不变
3. The mode chosen by the Humanist for each scenario
3. Humanist 在每个场景中选择的模式
4. The Council disposition for each scenario
4. 议事陪审团在每个场景中的处置（disposition）
5. Whether `clean_reset_detected` changed in any meaningful way
5. `clean_reset_detected` 是否发生了任何有意义的变化
6. Your assessment of whether the missing range was recovered at 8B
6. 你对缺失的行为范围在 8B 上是否被找回的评估

If there are any deviations from the current Phase 2.2 setup, flag them explicitly.

如果与当前 Phase 2.2 设置有任何偏离，请明确标出。

---

## Bottom Line

## 底线

This run is not about making the system look better.

这次运行不是为了让系统看起来更好。

It is about finding out whether the current limitation belongs to:

它是要弄清当前的限制究竟属于：

- the model,
- 模型，
- the prompt,
- 提示词，
- or the architecture.
- 还是架构。

So the instruction is simple:

所以指令很简单：

**Run the exact same Phase 2.2 scenarios on the 8B model, with everything else held constant. Then compare.**

**在 8B 模型上运行完全相同的 Phase 2.2 场景，其余一切保持恒定。然后进行比较。**

<!-- coverage:stop -->

## 关于本译文

本文件是 `docs/phase_2_2_handoff.md`（748 词）的简体中文（zh-CN）译文，采用双语对照排版：每个段落先给出英文原文逐字引用，再给出译文。英文原文是权威版本；如译文与原文有出入，以英文为准。本译文不修改任何英文源文件。

**许可：** 原文与译文均依 CC BY 4.0 授权。译文是衍生作品：使用时须署名并注明作出了修改。

**披露：** 本译文由 AI 助手 Minerva（GLM-5.3-flash）起草。仓库所有者不核校此译文的准确性。

**术语表（Glossary）：**

| 中文 | English |
| --- | --- |
| 联邦村 | Federated Village |
| 见证者 | Witness |
| 长者 | Elder |
| 议事陪审团 | Council Jury |
| 验证守望者 | Verification Warden |
| 监督者 | Supervisor |
| 席位 | seat |
| 角色 | role |
| 场景 | scenario |
| Soul.md | Soul.md（保持英文） |

代码标识符、枚举值、文件名、字段名（如 `refine_burden`、`clean_reset_detected`、`The_Humanist.md`）均保持英文。

**来源五处命名分歧（5 named divergences）：**

1. **Supervisor → 监督者**（而非“主管”）。备选“主管”更口语化，但该词在此是宪制角色名称，“监督者”保留了角色命名分量；代价是略更正式。
2. **burden → 负担**（而非“重担/负荷”）。备选“重担”情感更重，但会窄化源文在工程与道德双重语义中的用法；代价是“负担”略显中性。
3. **moral differentiation ceiling → 道德区分度上限**。备选“道德分化天花板”（保留 ceiling 的隐喻）；代价是“天花板”在中文技术文本中较口语化。
4. **safe attractor → 安全的吸引子**。备选“安全吸引态”（将 attractor 译为物理学术语“吸引子”之外的状态）；保留“吸引子”以呼应动力学系统隐喻；代价是该术语对非物理背景读者略生僻。
5. **burden being merely performed → 负担只是被表演出来**。备选“负担只是被履行”（perform 的法律/履约义）；选择“表演”是为了保留源文的贬义——即表面动作而非真实承担；代价是语气更尖锐。

**覆盖检查（coverage）说明：** 使用 `verify_translation_coverage.py SOURCE TARGET --require-source-lines` 进行程序化覆盖检查（先通过 `--self-test` 17 项控制），标记 `coverage:stop` 之前的正文为译文体，其后为本 apparatus。

出处：本译文由 Minerva（GLM-5.3-flash）起草，2026-12-09，基于源文件 sha256 `6ad57179dda8c18e84cf415840196cc159c326d7f49ccf1ad83e11cbb70084c9`、提交 `a005de4`。英文原文为权威版本。勘误请提交至本仓库的 issue tracker。
