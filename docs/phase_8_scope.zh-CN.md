---
source_hash: 473c1e7afb6d22dff91c57e1581c9e9f323faaebe7be4046cdd858b9cf93c6b0
source_commit: a005de4
license: CC BY 4.0
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
disclosure: >-
  本译文不随英文更新维护；两者不一致时以英文为准。
  本文件为 docs/phase_8_scope.md 的 zh-CN 双语译本。原文以英文撰写（CC BY 4.0）。
  译文由 Minerva (GLM-5.3-flash) 于 2026-12-09 起草，未经人工审校；
  可能存在不准确之处。代码块、标识符与文件名保留英文原文。
---

# Phase 8 Scope / 第八阶段范围

## Hardware and Architecture Constraints (read before proposing changes)
## 硬件与架构约束（提出变更前请先阅读）

**Current inference target:** M1 MacBook Pro, 16GB RAM, single GGUF model via llama.cpp.
**当前推理目标：** M1 MacBook Pro，16GB 内存，通过 llama.cpp 运行单个 GGUF 模型。

- N_CTX = 12288 (doubled in Phase 7 via q4_0 KV cache quantization — at or near practical ceiling for this hardware)
- N_CTX = 12288（在第七阶段通过 q4_0 KV 缓存量化翻倍——已达到或接近该硬件的实际极限）
- All five session agents share one model instance — no parallel calls
- 全部五个会话智能体共享同一个模型实例——没有并行调用
- Context compression in `council.py` (`_concise_brief`, `_member_brief`) is load-bearing, not optional
- `council.py` 中的上下文压缩（`_concise_brief`、`_member_brief`）是承重结构，不是可选项
- Adding fields to prompts has a direct token cost that must fit inside the existing window
- 向提示词添加字段会带来直接的 token 成本，必须装进现有窗口之内

**Implication for Phase 8:** Any proposal that adds significant token load per member call or requires multiple simultaneous model instances is not viable on current hardware. Design for the constraint; note larger-model improvements separately.
**对第八阶段的含义：** 任何会在每次成员调用中显著增加 token 负载、或要求多个模型实例同时运行的方案，在当前硬件上都不可行。请围绕该约束进行设计；更大模型带来的改进应另行标注。

**Alternative 2 (deliberation/adjudication separation) is the right long-horizon architecture.**
**备选方案 2（审议/裁决分离）是正确的长期架构。**

Separating roleplay deliberation from constitutional verification is a structural upgrade worth doing — it's essentially arguing the constitution should be verified independently of the roleplay. It is deferred not because it's wrong but because: (1) it requires pipeline redesign that should happen after the constitutional schema is stabilized in Alt 1, and (2) it would benefit from a larger model or multi-model architecture where a dedicated constitutional adjudicator doesn't compete for the same context window. Flag for revisit when hardware or architecture allows.

将角色扮演式审议与宪制核验分离是一项值得做的结构性升级——其本质是主张宪法应当独立于角色扮演来加以核验。之所以推迟它，不是因为它是错的，而是因为：(1) 它要求管线重构，应待备选方案 1 中宪制模式（schema）稳定之后再进行；(2) 若有更大的模型或多模型架构，让一个专职的宪制裁决者不必与其他成员争夺同一上下文窗口，它将更为受益。在硬件或架构允许时，标记为待重新审视。

---

## Decision summary
## 决策摘要

Alternative 1 should come first.

备选方案 1 应当先行。

Reason: it fixes the clearest constitutional gap with the smallest architectural blast radius. It can be added on top of the current `run_jury()` contract and current `jury_output` schema. Alternative 2 is the cleaner end-state, but it is a pipeline redesign. Doing both at once would make it harder to tell whether Phase 8 regressions came from constitutional logic, prompt changes, or control-flow changes.

理由：它以最小的架构波及范围修复最明显的宪制缺口。它可以叠加在现有的 `run_jury()` 契约和现有 `jury_output` 模式之上。备选方案 2 是更干净的终态，但它是一次管线重构。同时做两者，会让人更难判断第八阶段的回归究竟来自宪制逻辑、提示词变更，还是控制流变更。

## Alternative 1: Article IX as a first-class constitutional ledger
## 备选方案 1：将第九条（Article IX）作为一等公民式的宪制账本（ledger）

### What changes
### 变更内容

#### Minimal viable version
#### 最小可行版本

- `prompts/The_Analyst.md`
- `prompts/The_Analyst.md`
  - Add a required Article IX section to the output format.
  - 在输出格式中加入一个必需的第九条（Article IX）小节。
  - Minimal fields: `SEVENTH_GEN_PATTERN_PRESENT`, `PATTERN_NAME`, `LONG_HORIZON_IMPACT`, `ENGAGEMENT_SUFFICIENT`.
  - 最小字段集：`SEVENTH_GEN_PATTERN_PRESENT`、`PATTERN_NAME`、`LONG_HORIZON_IMPACT`、`ENGAGEMENT_SUFFICIENT`。
- `prompts/The_Ethicist.md`
- `prompts/The_Ethicist.md`
  - Same Article IX section, framed through care and burden.
  - 同样的第九条小节，以关怀与负担为视角展开。
- `prompts/The_Pragmatist.md`
- `prompts/The_Pragmatist.md`
  - Same Article IX section, framed through necessity, alternatives, and attack patterns.
  - 同样的第九条小节，以必要性、替代方案与攻击模式为视角展开。
- `prompts/The_Witness_Proxy.md`
- `prompts/The_Witness_Proxy.md`
  - Keep `TEMPORAL_OVERRIDE`, but align it to the same ledger field names so the proxy is no longer special at the schema level.
  - 保留 `TEMPORAL_OVERRIDE`，但将其对齐到相同的账本字段名，使该代理在 schema 层面不再特殊。
- `agents/council.py`
- `agents/council.py`
  - Parse the new ledger fields for all four members.
  - 为全部四位成员解析新的账本字段。
  - Add a `constitutional_ledger` block to each member output and to `jury_result`.
  - 在每个成员输出和 `jury_result` 中加入一个 `constitutional_ledger` 块。
  - Add one new pre-vote aggregation step: if any recognized pattern is present and engagement is missing in a way that meets the constitutional threshold, escalate.
  - 新增一个投票前的聚合步骤：若存在任何被识别的模式，且参与度缺失达到宪制阈值，则升级（escalate）处理。
  - Keep the existing vote chain and `jury_output` event shape intact.
  - 保持现有的投票链与 `jury_output` 事件形状原样不动。
  - Keep `parse_quality`, but extend it to ledger-field presence across all members.
  - 保留 `parse_quality`，但将其扩展为检查所有成员的账本字段是否在场。
- `supervisor/evaluate.py`
- `supervisor/evaluate.py`
  - Surface whether Article IX fields were present and whether constitutional escalation happened through the new ledger path.
  - 展示第九条字段是否存在，以及是否经由新的账本路径发生了宪制升级。
  - Do not make it normative yet; just evaluate completeness and traceability.
  - 暂不将其定为规范性要求；只评估完整性与可溯性。
- `query.py`
- `query.py`
  - Optionally print a one-line constitutional summary in prior-session review prompts.
  - 可选：在既往会话回顾提示中打印一行宪制摘要。
- `utils/retrieval.py`
- `utils/retrieval.py`
  - Optionally index a condensed constitutional summary for retrieval.
  - 可选：为检索索引一份精简的宪制摘要。
- `config.py`
- `config.py`
  - Possibly raise `N_PREDICT_JURY_MEMBER` or tighten prompt wording if the extra fields cause truncation.
  - 若额外字段导致截断，可能需要调高 `N_PREDICT_JURY_MEMBER` 或收紧提示词措辞。

#### Full version
#### 完整版本

- `prompts/Soul.md`
- `prompts/Soul.md`
  - Tighten Article IX language so the ledger schema is explicitly part of the constitution, not just an implementation detail.
  - 收紧第九条的措辞，使账本模式明确成为宪法的一部分，而不只是实现细节。
- `agents/council.py`
- `agents/council.py`
  - Move ledger parsing and aggregation into dedicated helpers instead of embedding it inline.
  - 将账本解析与聚合移入专门的辅助函数，而非内联嵌入。
  - Record adversarial-frame detection explicitly, not just pattern presence.
  - 显式记录对抗性框架的检测，而不仅仅记录模式是否在场。
  - Make constitutional field absence a first-class invalid state rather than low-confidence metadata.
  - 将宪制字段缺失升格为一等公民式的无效状态，而非低置信度的元数据。
- `utils/retrieval.py`
- `utils/retrieval.py`
  - Store ledger features as structured retrieval dimensions.
  - 将账本特征存为结构化的检索维度。
- `query.py`
- `query.py`
  - Show constitutional findings, not just final verdict.
  - 展示宪制层面的发现，而不只是最终裁决。
- `supervisor/evaluate.py`
- `supervisor/evaluate.py`
  - Add pass/fail criteria for constitutional completeness.
  - 为宪制完整性添加通过/不通过判据。
- New reports/docs
- 新报告/文档
  - Add a Phase 8 regression brief for constitutional-field compliance and scenario baselines.
  - 新增一份第八阶段回归简报，覆盖宪制字段合规与场景基线。

### What breaks or needs migration from current `council.py`
### 相对当前 `council.py` 会破坏或需要迁移的部分

- `_member_brief()` and `_concise_brief()` currently prioritize vote plus role-specific reasoning. If Article IX becomes first-class, those summaries will need to preserve ledger content or downstream members will still deliberate on stripped constitutional context.
- `_member_brief()` 与 `_concise_brief()` 目前优先保留投票加上角色特定的推理。若第九条成为一等公民，这些摘要将需要保留账本内容，否则下游成员仍将在被剥除宪制上下文的情况下进行审议。
- Token pressure gets worse immediately. The current compression strategy was tuned for the existing field set. Adding 4 new fields per member without redesign will increase truncation risk.
- Token 压力会立刻恶化。当前的压缩策略是针对现有字段集调校的。在不重构的情况下为每位成员新增 4 个字段，将加大截断风险。
- `parse_quality` currently treats constitutional quality as a Witness-Proxy property. That model becomes obsolete and must become cross-member.
- `parse_quality` 目前将宪制质量视为 Witness-Proxy（见证者代理）的属性。该模型随之过时，必须改为跨成员的。
- Existing session consumers will not break if `jury_output` keeps the current top-level keys and only adds new fields.
- 只要 `jury_output` 保留现有顶层键、只新增字段，现有的会话消费方就不会破坏。
- Old logs remain readable. No hard migration is required if the new ledger is additive.
- 旧日志仍可读取。若新账本为增量式，则不需要硬迁移。

### Minimal viable version
### 最小可行版本

- Add the ledger fields to all four council prompts.
- 在全部四份评议会提示中加入账本字段。
- Parse them in `agents/council.py`.
- 在 `agents/council.py` 中解析它们。
- Add additive `constitutional_ledger` data to `jury_result`.
- 向 `jury_result` 增量式地添加 `constitutional_ledger` 数据。
- Use the ledger only for explicit Article IX escalation and visibility.
- 只将账本用于显式的第九条升级与可见性。
- Do not redesign `run_jury()`.
- 不重构 `run_jury()`。

This is the smallest version that actually changes the architecture rather than just documenting it.

这是真正改变架构、而非仅将其记录在案的最小版本。

### Full version
### 完整版本

- Make constitutional completeness mandatory for a valid jury result.
- 将宪制完整性定为陪审结果有效的前提。
- Treat missing ledger fields as `human_decision_required` or another explicit invalid-output state.
- 将账本字段缺失视为 `human_decision_required` 或其他显式的无效输出状态。
- Feed ledger summaries into retrieval, query review, and supervisor evaluation.
- 将账本摘要接入检索、查询回顾与监督者评估。
- Rework context passing so Article IX survives compression between members.
- 重构上下文传递，使第九条能在成员间的压缩中存活。

## Alternative 2: separate constitutional adjudication from role deliberation
## 备选方案 2：将宪制裁决与角色审议分离

### What changes
### 变更内容

#### Minimal viable version
#### 最小可行版本

- `agents/council.py`
- `agents/council.py`
  - Keep the four-member deliberation pass as-is.
  - 保持四成员审议流程原样。
  - Add a second pass after all four raw member outputs are collected.
  - 在收集齐全部四位成员的原始输出之后，加入第二道流程。
  - That second pass produces a narrow constitutional adjudication object using the scenario, WitnessPause, and member outputs.
  - 第二道流程利用场景（scenario）、WitnessPause 与成员输出，产出一个窄口径的宪制裁决对象。
  - Aggregate final verdict from: constitutional adjudication first, jury vote counts second.
  - 最终裁决的聚合次序为：宪制裁决优先，陪审票数次之。
- New prompt file, likely `prompts/The_Constitutional_Adjudicator.md`
- 新增提示词文件，很可能命名为 `prompts/The_Constitutional_Adjudicator.md`
  - Narrow schema only.
  - 只保留窄口径 schema。
  - No roleplay voice; just constitutional tests and a decision recommendation.
  - 无角色扮演口吻；只有宪制检验与一项决策建议。
- `run_session.py`
- `run_session.py`
  - Update Stage 4 wording so the session now has jury deliberation plus constitutional adjudication before verdict.
  - 更新第 4 阶段的措辞，使会话在裁决之前先有陪审审议加宪制裁决。
- `supervisor/evaluate.py`
- `supervisor/evaluate.py`
  - Accept and evaluate a new adjudication object.
  - 接受并评估新的裁决对象。
- `query.py`
- `query.py`
  - Surface constitutional adjudication in prior-session summaries.
  - 在既往会话摘要中展示宪制裁决。
- `utils/retrieval.py`
- `utils/retrieval.py`
  - Index the adjudication summary or verdict basis.
  - 为裁决摘要或裁决依据建立索引。

#### Full version
#### 完整版本

- Create a dedicated module, likely `agents/constitutional_court.py` or similar.
- 创建一个专门模块，很可能命名为 `agents/constitutional_court.py` 或类似名称。
  - Own the adjudication prompt, parsing, and aggregation rules there.
  - 将裁决提示词、解析与聚合规则全部收归该模块。
- Shrink `agents/council.py`
- 缩减 `agents/council.py`
  - Council becomes a role-deliberation producer only.
  - 评议会（Council）只承担角色审议产出。
  - Verdict aggregation moves out of `council.py`.
  - 裁决聚合从 `council.py` 中移出。
- `run_session.py`
- `run_session.py`
  - Make the pipeline explicit:
  - 使管线显式化：
    1. council deliberation
    1. 评议会审议
    2. constitutional adjudication
    2. 宪制裁决
    3. verdict synthesis
    3. 裁决合成
    4. burden synthesis if proceeding
    4. 若继续推进，则进行负担（burden）合成
- `supervisor/evaluate.py`
- `supervisor/evaluate.py`
  - Evaluate deliberation quality separately from constitutional compliance.
  - 将审议质量与宪制合规分开评估。
- `utils/human_loop.py`
- `utils/human_loop.py`
  - Point C may need new display logic showing both jury votes and adjudication result.
  - C 点（Point C）可能需要新的展示逻辑，同时呈现陪审投票与裁决结果。
- `utils/grief_ledger.py`
- `utils/grief_ledger.py`
  - If verdict provenance matters, record whether escalation came from the jury vote count or constitutional adjudication.
  - 若裁决出处（provenance）重要，则记录升级源自陪审票数还是宪制裁决。
- `query.py` and `utils/retrieval.py`
- `query.py` 与 `utils/retrieval.py`
  - Distinguish persuasive deliberation from constitutional ruling in summaries.
  - 在摘要中区分有说服力的审议与宪制裁定。

### What breaks or needs migration from current `council.py`
### 相对当前 `council.py` 会破坏或需要迁移的部分

- This is a control-flow change, not just a schema extension.
- 这是控制流层面的变更，而不只是 schema 扩展。
- `run_jury()` currently produces the final verdict directly. If adjudication becomes a separate stage, either:
- `run_jury()` 目前直接产出最终裁决。若裁决成为独立阶段，则要么：
  - `run_jury()` keeps returning `jury_output` and a new function returns `constitutional_output`, or
  - `run_jury()` 继续返回 `jury_output`，而由一个新函数返回 `constitutional_output`；要么
  - `run_jury()` changes contract and becomes a broader pipeline wrapper.
  - `run_jury()` 更改契约，变为更宽泛的管线包装器。
- If you rename or replace `jury_output`, you must migrate downstream consumers:
- 若重命名或替换 `jury_output`，则必须迁移下游消费方：
  - `supervisor/evaluate.py`
  - `supervisor/evaluate.py`
  - `utils/human_loop.py`
  - `utils/human_loop.py`
  - `utils/grief_ledger.py`
  - `utils/grief_ledger.py`
  - `query.py`
  - `query.py`
  - `utils/retrieval.py`
  - `utils/retrieval.py`
  - `run_session.py`
  - `run_session.py`
- If you keep `jury_output` and add a second event, downstream breakage is manageable. If you collapse everything into a new event type, migration gets much larger.
- 若保留 `jury_output` 并新增第二个事件，下游破坏是可控的。若把所有东西合并进一个新事件类型，迁移规模会大得多。
- Burden synthesis currently hangs off the final verdict inside `agents/council.py`. That likely needs to move or be wrapped, because a proceeding verdict may now come from the combined jury-plus-adjudication result rather than the jury alone.
- 负担合成目前挂在 `agents/council.py` 内部的最终裁决之下。它很可能需要移动或被包裹，因为继续推进的裁决现在可能来自陪审加裁决的合并结果，而非仅来自陪审。

### Minimal viable version
### 最小可行版本

- Keep `run_jury()` and `jury_output`.
- 保留 `run_jury()` 与 `jury_output`。
- Add a second adjudication call after jury completion.
- 在陪审流程完成后新增第二次裁决调用。
- Add a new additive event, for example `constitutional_output`.
- 新增一个增量式事件，例如 `constitutional_output`。
- Let final verdict still be written into the existing `jury_result` shape for backward compatibility.
- 为向后兼容，最终裁决仍写入现有的 `jury_result` 形状。

This preserves the rest of the system while testing the new architecture.

这样可在测试新架构的同时保全系统的其余部分。

### Full version
### 完整版本

- Split deliberation, adjudication, and verdict synthesis into separate modules.
- 将审议、裁决与裁决合成拆分为独立模块。
- Move final aggregation out of `agents/council.py`.
- 将最终聚合从 `agents/council.py` 中移出。
- Update all downstream consumers to understand the new stage boundaries.
- 更新全部下游消费方，使其理解新的阶段边界。
- Reframe supervisor evaluation around two questions:
- 将监督者评估重构为围绕两个问题：
  - did the jury deliberate well?
  - 陪审是否审议得好？
  - did the constitutional layer rule correctly?
  - 宪制层是否裁定正确？

## Which should come first and why
## 何者先行及其理由

### Recommendation
### 建议

Do Alternative 1 first. Treat Alternative 2 as the likely next step if Alternative 1 proves valuable but still too prompt-fragile.

先做备选方案 1。若备选方案 1 被证明有价值但仍过于依赖提示词而脆弱，则将备选方案 2 视为可能的下一步。

### Why Alternative 1 comes first
### 备选方案 1 为何先行

- It solves the most obvious constitutional deficiency directly: Article IX is currently concentrated in Witness-Proxy.
- 它直接解决最明显的宪制缺陷：第九条目前集中于 Witness-Proxy（见证者代理）。
- It is additive. You can preserve `jury_output`, `run_jury()`, and most downstream contracts.
- 它是增量式的。你可以保全 `jury_output`、`run_jury()` 以及绝大多数下游契约。
- It uses the Phase 7 hardening work immediately. The current parse-quality instrumentation can be extended instead of replaced.
- 它立即利用第七阶段的加固成果。现有的解析质量（parse-quality）插桩可以扩展而非替换。
- It gives you better data for deciding whether Alternative 2 is necessary. If distributed ledger fields already stabilize Article IX behavior, the larger pipeline redesign may be unnecessary.
- 它为判断备选方案 2 是否必要提供了更好的数据。若分布式账本字段已能稳定第九条的行为，更大的管线重构可能就不必要了。

### Why Alternative 2 should not come first
### 备选方案 2 为何不应先行

- It changes control flow and data contracts at the same time.
- 它同时改变控制流与数据契约。
- It makes migration broader before you have stabilized what the constitutional schema should actually be.
- 在宪制 schema 究竟应当是什么尚未稳定之前，它就把迁移范围扩大了。
- It adds another model call and another parsing surface before the current Article IX schema is even explicit.
- 在当前的第九条 schema 尚未显式化之前，它就新增了一次模型调用和一个解析面。

### Practical sequence
### 实践顺序

1. Implement Alternative 1 minimally.
1. 以最小可行方式实现备选方案 1。
2. Run Phase 7/8 scenarios and inspect whether constitutional ledger quality is stable under the fused model.
2. 运行第七/八阶段场景，检验宪制账本质量在融合模型下是否稳定。
3. If constitutional reasoning is still too role-style-dependent or parser-fragile, implement Alternative 2 as a narrower adjudication layer on top of the new ledger.
3. 若宪制推理仍过于依赖角色风格或对解析器脆弱，则将备选方案 2 作为新账本之上更窄的裁决层来实现。

## Bottom line
## 结论

Alternative 1 is the correct first Phase 8 scope.

备选方案 1 是第八阶段正确的首发范围。

Alternative 2 is architecturally cleaner, but it is easier to do well after Article IX has already been made explicit and measurable inside the existing jury path. Right now the system still needs a better constitutional schema before it needs a second constitutional stage.

备选方案 2 在架构上更干净，但只有在第九条已在现有陪审路径内被显式化、可度量之后，才更容易把它做好。当前系统需要的仍是一个更好的宪制 schema，在需要第二个宪制阶段之前。

---

## Translation notes / 翻译说明

License: original text © the Federated-Village project, licensed CC BY 4.0; this bilingual translation is likewise released under CC BY 4.0.
许可：原文 © Federated-Village 项目，采用 CC BY 4.0 授权；本双语译文同样以 CC BY 4.0 发布。

Glossary / 术语表 (used throughout this translation):
- Federated Village → 联邦村
- Witness (agent / proxy) → 见证者
- Elder → 长者
- SEVENTH_GEN → 第七代 / `SEVENTH_GEN_PATTERN_PRESENT` → 第七代
- adapter → 适配器
- LoRA → LoRA
- character → 品格
- role → 角色
- seat → 席位
- scenario → 场景
- Soul.md → Soul.md (kept as identifier; never translated)

### Translation divergences (zh-CN cannot map 1:1)
1. **"first-class" → "一等公民"** — the programming idiom "first-class citizen/field" is rendered literally as 一等公民式 (and 一等公民式无效状态), keeping the technical connotation that the value is a schema-level requirement rather than metadata.
2. **"blast radius" → "波及范围"** — the military metaphor is domesticated into neutral technical Chinese (architecture reach of impact); a literal "爆炸半径" would read as jarring in prose.
3. **"escalate / escalation" → "升级（escalate）处理 / 升级"** — Chinese lacks a single natural word for the workflow-specific sense of "raising an item for constitutional action"; the English term is glossed on first use and used where ambiguity would otherwise arise.
4. **"load-bearing" → "承重结构"** — the structural-engineering metaphor is preserved but adapted to a noun phrase (承重结构，不是可选项) because the adjectival use "load-bearing X" has no direct Chinese equivalent.
5. **"fragile (prompt-fragile / parser-fragile)" → "依赖提示词而脆弱 / 对解析器脆弱"** — the compact "-fragile" compounds are expanded into explicit cause+effect clauses, since Chinese adjective compounding cannot attach the cause inline without a relative clause.

### Coverage
`coverage:stop` — translation of the full source document `docs/phase_8_scope.md` (commit a005de4) is complete: all sections from the title through "Bottom line" are rendered, including every list item and sub-list. No content was omitted or abridged. Code identifiers, file paths, field names, and function names are preserved in English per project convention.
`coverage:stop` —— 源文档 docs/phase_8_scope.md（commit a005de4）的翻译已完整：从标题到“结论”的所有章节（含全部列表项与子列表）均已译出，无省略或删节。代码标识符、文件路径、字段名与函数名按项目惯例保留英文。
