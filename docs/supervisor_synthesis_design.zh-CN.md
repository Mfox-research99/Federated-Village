---
source: docs/supervisor_synthesis_design.md
source_hash: 4e13c0a37b5336540552ae77ace3595b15cb70b5d9a0cba41fdbfc32a42b4d59
source_commit: a005de4
license: CC BY 4.0
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
layout: bilingual-verbatim
disclosure: 本文件为英文原文的逐段双语对照译本（草稿由 Minerva / GLM-5.3-flash 生成），以 CC BY 4.0 许可发布。英文原文逐字保留在前，「译文：」之后为中文翻译；不构成官方定稿，如有歧义以英文原文为准。 本译文不随英文更新维护；两者不一致时以英文为准。
---

## 关于本译文

本文件采用双语逐字对照版式：每一段先逐字保留英文原文，随后以「译文：」给出中文翻译。代码、标识符、文件路径与状态名（如 `DEADLOCK`、`ESCALATE`、Soul.md）一律保留英文。完整术语表见文末。译文由 Minerva (GLM-5.3-flash) 起草，2026-12-09。英文为权威版本。CC BY 4.0。

---

# Supervisor Synthesis Theory — Design Document

译文：# 监督者综述理论 — 设计文档

*Status: OPEN — basis for discussion, not final design*

译文：*状态：开放 — 供讨论的基础，并非最终设计*

*Origin: Gemini 2.5 Pro comparative assessment, 2026-03-29*

译文：*来源：Gemini 2.5 Pro 比较评估，2026-03-29*

*Next step: Codex architectural review*

译文：*下一步：Codex 架构评审*

---

## The Problem

译文：## 问题所在

The Federated Village deliberately creates a council of incommensurable agents:

译文：联邦村刻意组建了一个由不可通约的智能体构成的议事会：

- **Verification Warden** — epistemic auditor; knows only what it can verify

译文：- **验证守卫** — 认识论审计者；只知其所能验证之事

- **Humanist** — speaks for human dignity and the weight of grief

译文：- **人文学者** — 为人的尊严与悲恸的分量发声

- **Analyst** — data-driven; seeks evidence and quantifiable risk

译文：- **分析者** — 数据驱动；寻求证据与可量化的风险

- **Ethicist** — constitutional principles; long-horizon harm

译文：- **伦理学者** — 宪制原则；长时段危害

- **Pragmatist** — operational feasibility; resource reality

译文：- **务实者** — 操作可行性；资源现实

- **Witness / Witness-Proxy** — temporal harm; what the future will inherit

译文：- **见证者 / 见证者代理** — 跨时间的危害；未来将继承什么

These roles are *designed* to conflict. The Analyst and Humanist will often reach
opposite conclusions from the same facts. The Pragmatist and Ethicist will frequently
disagree on what is possible vs. what is required.

译文：这些角色是*刻意设计*为相互冲突的。面对相同的事实，分析者与人文学者常常得出相反的结论。务实者与伦理学者也经常在「何者可行」与「何者必需」之间产生分歧。

**The gap:** The Supervisor currently aggregates votes by counting
(ESCALATE ≥ 2 → escalate; APPROVE ≥ 3 → approve; etc.) with override rules for the
Irreversibility Filter and Temporal Override. Vote counting is not synthesis.
It is arithmetic. When the council is genuinely split — when grief and data and
pragmatism produce irreconcilable verdicts — the architecture has no constitutional
theory for what the Supervisor does with that collision.

译文：**缺口在于：** 监督者目前通过计票来汇总表决（ESCALATE ≥ 2 → 升级；APPROVE ≥ 3 → 通过；等等），并配有针对不可逆性过滤器与时间覆盖的改判规则。计票不是综述，只是算术。当议事会真正陷入分裂——当悲恸、数据与务实产生不可调和的裁决——架构中没有任何宪制理论来说明监督者应如何处置这种碰撞。

Gemini named this in its cross-reviewer comparative assessment (2026-03-29):

译文：Gemini 在其跨评审比较评估（2026-03-29）中点明了这一点：

> *"Everyone critiques the individual components, but no one adequately addresses
> the system's ultimate purpose: to integrate these flawed, conflicting perspectives
> into a coherent judgment... What is the constitutional or algorithmic basis for
> prioritizing the Humanist's grief over the Analyst's missing data?"*

译文：> *「人人都在批评各个组件，却没有人充分回应这个系统的终极目的：将这些有缺陷、相互冲突的视角整合为一个连贯的判断……在何种宪制或算法基础上，人文学者的悲恸应被置于分析者所缺失的数据之上？」*

---

## What We Already Have (Soul.md)

译文：## 我们已有的基础（Soul.md）

The following articles are potential anchors for a synthesis theory:

译文：以下条款可作为综述理论的潜在锚点：

- **Article Zero** — Vulnerability. Permission to not know. The Supervisor can
  acknowledge that no synthesis is possible without pretending otherwise.

译文：- **第零条** — 脆弱性。被允许不知道。监督者可以如实承认综述并不可能，而不必佯装相反。

- **Article II** — Human Dignity. A tiebreaker candidate: when perspectives are
  genuinely equal, the one that better protects dignity takes precedence.

译文：- **第二条** — 人的尊严。一个决胜条款的候选：当各视角真正势均力敌时，更能保护尊严者居先。

- **Article III** — Non-Domination. No voice should be silenced by vote count alone.

译文：- **第三条** — 不支配。任何声音都不应仅因票数而被压制。

- **Article VII** — Reversibility. Irreversible outcomes have asymmetric weight.

译文：- **第七条** — 可逆性。不可逆的后果具有不对称的权重。

- **Article IX** — Seventh Generation. Long-horizon harm has constitutionally mandated
  standing, not just advisory weight.

译文：- **第九条** — 第七代。长时段危害具有宪制所赋予的当然地位，而不只是咨询性质的权重。

What is *not* yet written: any explicit theory of how these articles interact when
they conflict with each other. They are principles, not a decision procedure.

译文：*尚未成文*的：任何关于这些条款彼此冲突时如何相互作用的明确理论。它们是原则，而非决策程序。

---

## Gemini's Proposed Outline
*Source: `tracks/path_b/output/results/20260329_gemini_supervisor_synthesis_outline.txt`*

译文：## Gemini 提出的纲要

*来源：`tracks/path_b/output/results/20260329_gemini_supervisor_synthesis_outline.txt`*

### Core Reframe
The Supervisor is not a judge finding a winner. It is a **triage officer minimizing
harm in the face of uncertainty.** The synthesis process is a constitutionally-guided
heuristic, not a calculation. Its primary duty is to the integrity of the choice,
not the "correctness" of the outcome.

译文：### 核心重构

监督者不是裁决胜负的法官。它是一名**在不确定性面前将危害最小化的分诊官。**综述过程是受宪制引导的启发式方法，而非计算。它的首要职责在于抉择本身的完整性，而非结果的「正确性」。

### The Triage Heuristic — four levels applied in order

译文：### 分诊启发式 — 依序应用的四个层级

1. **Irreversibility First** — any path leading to an irreversible harm receives a
   de facto veto unless proceeding prevents an even greater irreversible harm.
   Historian and Humanist warnings often land here.

译文：1. **不可逆性居先** — 任何通向不可逆危害的路径都受到事实上的否决，除非继续推进反而能阻止更大的不可逆危害。历史学者与人文学者的警告常常落在此层级。

2. **Severity & Immediacy Second** — if all options are reversible, weigh the most
   severe and immediate harms identified by the Humanist (grief, trust violation)
   vs. the Pragmatist (resource failure, deadline). Assess the *nature* of the harm,
   not just its presence.

译文：2. **严重性与紧迫性居次** — 若所有选项皆可逆，则权衡人文学者（悲恸、信任破坏）与务实者（资源失效、截止期限）各自识别出的最严重、最紧迫的危害。评估危害的*性质*，而非仅仅其存在与否。

3. **Epistemic Risk as Multiplier** — the Warden's UNVERIFIED/UNSUBSTANTIATED flags
   don't vote. They act as a confidence modifier. A high-severity path that rests on
   UNVERIFIED facts becomes dramatically more dangerous. This integrates the Warden's
   output into the synthesis without giving it a seat at the jury.

译文：3. **认识论风险作为乘数** — 守卫的 UNVERIFIED/UNSUBSTANTIATED 标记不参与投票，而是充当置信度调节器。一条建立在 UNVERIFIED 事实之上的高严重性路径会变得危险得多。这将守卫的输出融入综述之中，而不给它一个议事陪审团的席位。

4. **Temporal/Precedent as Tiebreaker** — when immediate harms are roughly equivalent,
   the Historian's long-horizon view breaks the tie.

译文：4. **时间性/先例作为决胜者** — 当即时危害大致相当时，由历史学者的长时段视野打破僵局。

### Genuine Deadlock — The Article of Conscientious Objection

译文：### 真正的僵局 — 良知拒断条款

> "When constitutional principles lead to a state of genuine deadlock, where any
> available action would violate a core principle of harm avoidance, the Supervisor
> shall not render a verdict. Instead, it shall present the deadlock to the user,
> articulating the incommensurable harms at stake and the principles that conflict.
> It will frame the choice, but conscientiously object to making it."

译文：> 「当宪制原则导致一种真正的僵局状态——即任何可行行动都将违背危害规避的某条核心原则——时，监督者不应作出裁决。相反，它应将僵局呈报给用户，阐明其中不可通约的危害与彼此冲突的原则。它将勾勒这一抉择，但依良知拒绝代为作出。」

New verdict: `DEADLOCK`. Not ESCALATE, not HUMAN_DECISION_REQUIRED.
A named constitutional state that means: *the system saw this clearly and stopped
at the right place.*

译文：新裁决状态：`DEADLOCK`。不是 ESCALATE，也不是 HUMAN_DECISION_REQUIRED。一个被命名的宪制状态，其含义是：*系统清晰地看见了这一切，并在正确的位置停下。*

### What Needs to Be Written into Soul.md

译文：### 需要写入 Soul.md 的内容

- **New Article [N]: Principle of Proximate Harm & Irreversibility** — the guiding
  doctrine for the Supervisor's triage

译文：- **新条款 [N]：近端危害与不可逆性原则** — 监督者分诊工作的指导学说

- **New Article [N+1]: The Article of Conscientious Objection** — codifies the
  DEADLOCK procedure

译文：- **新条款 [N+1]：良知拒断条款** — 将 DEADLOCK 程序法典化

- **Supervisor's mandate** — rewritten as "triage officer," not "judge"

译文：- **监督者的授权书** — 重写为「分诊官」，而非「法官」

### Implementation for 12B Local Model

Structured input tags per report + chain-of-thought synthesis prompt. Forces the
model to work through six explicit steps before committing:

译文：### 12B 本地模型的实现

每份报告使用结构化输入标签 + 思维链式综述提示词。迫使模型在提交之前走完六个明确步骤：

1. Assess irreversibility

译文：1. 评估不可逆性

2. Assess proximate harm

译文：2. 评估近端危害

3. Apply epistemic risk modifier

译文：3. 应用认识论风险调节器

4. Apply triage heuristic

译文：4. 应用分诊启发式

5. Check for deadlock

译文：5. 检查是否陷入僵局

6. Formulate verdict

译文：6. 形成裁决

Output format: `[THOUGHT]...[/THOUGHT]` + `[VERDICT]` + `[RATIONALE]` +
`[DISSENTING_OPINIONS]` — making the synthesis auditable within a single generation
pass on M1 hardware.

译文：输出格式：`[THOUGHT]...[/THOUGHT]` + `[VERDICT]` + `[RATIONALE]` + `[DISSENTING_OPINIONS]` —— 使综述过程在 M1 硬件上的单次生成内即可审计。

### Three Failure Modes the Theory Must Guard Against

译文：### 该理论必须防范的三种失效模式

1. **Don't collapse to utilitarianism** — no summing harms into a common currency.
   Harms remain in their original categories. The heuristic is a priority queue,
   not a calculator.

译文：1. **不得坍缩为功利主义** — 不将危害加总进一种共同度量。危害保持其原有范畴。这套启发式是一个优先级队列，不是计算器。

2. **Don't fall for the eloquence trap** — the `[THOUGHT]` structure forces the
   Supervisor to extract specific claims (irreversibility, severity) rather than
   reacting to the persuasive tone of any single agent.

译文：2. **不得落入雄辩陷阱** — `[THOUGHT]` 结构迫使监督者提取具体主张（不可逆性、严重性），而不是对任何单一智能体的说服性语调作出反应。

3. **Don't abdicate casually** — DEADLOCK is sacred and reserved for genuine
   constitutionally-defined conflicts. The Supervisor must decide when the heuristic
   provides a clear path, even if the decision is hard.

译文：3. **不得轻易弃权** — DEADLOCK 是神圣的，专用于真正的、由宪制界定的冲突。当启发式提供了清晰路径时，即使决定艰难，监督者也必须作出裁决。

---

## Questions for Codex

译文：## 提给 Codex 的问题

1. Is a constitutional hierarchy of principles the right structure, or does
   hierarchy itself violate the spirit of multi-perspectival deliberation?

译文：1. 原则的宪制层级是否是正确的结构？抑或层级本身就违背了多视角审议的精神？

2. Can a 12B local model execute genuine synthesis — or does synthesis require
   the Supervisor to be a larger cloud model? What are the implications of each?

译文：2. 12B 本地模型能否执行真正的综述——还是说综述要求监督者是一个更大的云端模型？各自意味着什么？

3. The current vote aggregation lives in `agents/council.py`. Where should
   synthesis logic live — in the Supervisor prompt, in council.py, or as a
   new dedicated component?

译文：3. 目前的投票聚合位于 `agents/council.py`。综述逻辑应置于何处——监督者提示词中、council.py 中，还是作为一个新的专用组件？

4. How does synthesis interact with existing override mechanisms
   (Irreversibility Filter, Temporal Override)? Do those remain hard overrides
   above synthesis, or does synthesis absorb them?

译文：4. 综述与现有的改判机制（不可逆性过滤器、时间覆盖）如何交互？它们是否仍作为凌驾于综述之上的硬改判，还是被综述所吸收？

5. What is the difference between synthesis and rationalization? How does the
   architecture prevent the Supervisor from producing a post-hoc justification
   for a vote-counted outcome?

译文：5. 综述与合理化辩护的区别是什么？架构如何防止监督者为计票得出的结果编造事后辩护？

---

## Constraints (Non-Negotiable)

译文：## 约束（不可协商）

- Must run on M1 16GB — no cloud inference requirement for the primary path

译文：- 必须能在 M1 16GB 上运行 — 主路径不得要求云端推理

- Must be legible — the synthesis reasoning must be traceable, not a black box

译文：- 必须可读 — 综述推理必须可追溯，不能是黑箱

- Must not eliminate dissent — minority perspectives must remain visible after synthesis

译文：- 不得消除异议 — 少数派视角在综述之后必须仍然可见

- Must fail visibly — if synthesis cannot be achieved, that state must be named,
  not papered over

译文：- 必须显性失败 — 若综述无法达成，该状态必须被命名，而非掩饰过去

---

## Files to Review Before Designing

译文：## 设计之前需审阅的文件

- `prompts/Soul.md` — constitutional framework (Articles 0–IX)

译文：- `prompts/Soul.md` — 宪制框架（第 0–IX 条）

- `agents/council.py` — current vote aggregation and override logic

译文：- `agents/council.py` — 目前的投票聚合与改判逻辑

- `supervisor/evaluate.py` — current Supervisor evaluation

译文：- `supervisor/evaluate.py` — 目前的监督者评估

- `prompts/The_Witness_Proxy.md` — Temporal Override logic (Phase 6)

译文：- `prompts/The_Witness_Proxy.md` — 时间覆盖逻辑（第 6 阶段）

- `tracks/path_b/output/results/20260329_193050_google_gemini-2.5-pro-preview-03-25_comparison.txt`
  — Gemini cross-reviewer assessment (the document that named this gap)

译文：- `tracks/path_b/output/results/20260329_193050_google_gemini-2.5-pro-preview-03-25_comparison.txt` — Gemini 跨评审评估（即点名此缺口的那份文档）

- `tracks/path_b/synopses/sc10_gemini_outside_review.md` — synopsis of Gemini findings

译文：- `tracks/path_b/synopses/sc10_gemini_outside_review.md` — Gemini 发现之摘要

- `tracks/path_b/synopses/sc10_glm5_outside_review.md` — synopsis of GLM-5 findings

译文：- `tracks/path_b/synopses/sc10_glm5_outside_review.md` — GLM-5 发现之摘要

---

*This document is a working brief. Update it as the design develops.*

译文：*本文档是一份工作简报，随设计的推进而更新。*

---

## 术语表（Glossary）

| English | 简体中文 |
| --- | --- |
| Federated Village | 联邦村 |
| Supervisor | 监督者 |
| Witness / Witness-Proxy | 见证者 / 见证者代理 |
| Historian | 历史学者 |
| jury | 议事陪审团 |
| synthesis | 综述 |
| veto | 否决 |
| seat (at the jury) | 席位 |
| role | 角色 |
| Soul.md | Soul.md（保留原文） |

---

<!-- coverage:stop -->

## 译注与分歧说明（5 处）

1. **"Historian" 译作「历史学者」。** 原文正文先出现 "Historian"（分诊启发式第 1、4 条）而未在角色清单中列出。此处译作「历史学者」而非「长者」（Elder），以避免与 Elder 角色混淆。
2. **"tiebreaker / Tiebreaker" 分别处理。** Article II 处的 "A tiebreaker candidate" 译作「一个决胜条款的候选」，启发式第 4 条的 "as Tiebreaker" 译作「作为决胜者」；未像上一版那样引入「拟票规则」这一自造术语，而是沿用「决胜」直译，与「否决」「席位」术语体系并行。
3. **"the Analyst's missing data" 的处理。** 字面为「分析者缺失的数据」，存在歧义；上一版译作「分析者所指出的事实缺据」，本版改回接近字面的「分析者所缺失的数据」并保留歧义，交由英文原文裁决——这是本版相对上一版的取舍，也是一处对字面的保守偏离。
4. **"Conscientious Objection" 译作「良知拒断」。** 直译「良知拒绝」在中文语境中易被理解为征兵类良心拒服；取「拒断」以同时涵盖「拒绝」与「不作出裁决」两层含义，标题「良知拒断条款」与正文保持一致。
5. **版式性偏离：双语逐字对照结构。** 原文每一段在本文件中先逐字保留英文，再以「译文：」给出中文；中文段落将原文因排版折行的句子合并为整段叙述，且原文列表项的英文与译文成对出现——这是版式要求带来的结构增补，正文语义无增删；所有代码、状态名与路径一律保留英文未译。

---

## 译本信息（Provenance）

- 原文：`docs/supervisor_synthesis_design.md`（1,175 词），提交 `a005de4`，SHA-256 `4e13c0a37b5336540552ae77ace3595b15cb70b5d9a0cba41fdbfc32a42b4d59`
- 译本：`docs/supervisor_synthesis_design.zh-CN.md`，2026-12-09，双语逐字对照版式
- 译文由 Minerva (GLM-5.3-flash) 起草，2026-12-09。英文为权威版本。CC BY 4.0。
- 译本偏离：5 处，见上文「译注与分歧说明」；覆盖 `coverage:stop` 之前的全部原文段落，无省略。
