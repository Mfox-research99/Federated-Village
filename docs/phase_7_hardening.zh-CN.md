---
source: docs/phase_7_hardening.md
source_hash: fe08065b70c08e8f8bc570460c9c2ce30e5e8f4bba2079d0f3be7fe7c5949501
source_commit: a005de4
license: CC BY 4.0
target_language: zh-CN
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
disclosure: 本译文由 AI 助手翻译。仓库的所有者 Michael Fox 不懂中文，无法核校此译文的准确性。本译文不随英文更新维护；两者不一致时以英文为准。
---

> **翻译说明 / Translation note:** 本文件是 [docs/phase_7_hardening.md](phase_7_hardening.md)（提交 `a005de4`，源哈希 `fe08065b…9501`）的 zh-CN 译文，依据 CC BY 4.0 许可翻译发布。原文以英文为准；如译文与原文有出入，以原文为准。译文以中英对照段落呈现（每段先英文后中文）。代码、标识符、命令与文件名保持英文。This is a CC BY 4.0 bilingual (EN–zh-CN) translation of `docs/phase_7_hardening.md` at commit `a005de4`. The English original is authoritative. Code, identifiers, commands, and filenames remain in English. Draft by Minerva (GLM-5.3-flash), 2026-12-09.

# Phase 7 Hardening — Parse Quality and Constitutional Check Instrumentation
# 第 7 阶段加固 —— 解析质量与宪制性检查的可观测性插桩

**Date:** 2026-03-27
**日期：** 2026-03-27

**Phase:** 7 (LoRA integration — pre-model-swap hardening)
**阶段：** 7（LoRA 集成 —— 模型切换前的加固）

**Files changed:** `agents/council.py`, `agents/base.py`
**改动文件：** `agents/council.py`、`agents/base.py`

**Reviewed by:** Codex (architectural review `docs/codex_review_01.md`) + Claude Code
**评审者：** Codex（架构评审 `docs/codex_review_01.md`）+ Claude Code

---

## Why this was done
## 为什么做这些改动

The Codex architectural review (see `docs/codex_review_01.md`) identified a class of silent failure modes
that would become dangerous specifically during the Phase 7 model swap (LoRA-fused GGUF replacing
Mistral-Nemo as the primary inference model). The core risk:

Codex 架构评审（见 `docs/codex_review_01.md`）发现了一类静默失败模式，这类失败恰恰会在第 7 阶段
的模型切换（以 LoRA 融合的 GGUF 取代 Mistral-Nemo 作为主推理模型）期间变得危险。核心风险是：

> A model that becomes slightly more free-form does not fail loudly. It causes the parser to fall back
> to guessing, and the constitutional check (Irreversibility Filter + Temporal Override) silently passes
> because absent fields are indistinguishable from NOT_TRIGGERED fields.

> 一个变得略微更自由发挥的模型不会大声失败。它会让解析器退回到猜测，而宪制性检查
> （不可逆性过滤器 + 时间覆盖，即 Irreversibility Filter + Temporal Override）会静默通过，
> 因为缺失的字段与 NOT_TRIGGERED 字段无法区分。

These changes add **observability** — not behavioral changes — so that parse drift shows up in logs
and `jury_result` data immediately after the model swap, rather than being discovered via verdict
quality regression.

这些改动增加的是**可观测性**——而非行为改动——目的是让解析漂移在模型切换之后立即体现在日志和
`jury_result` 数据中，而不是等到裁决质量出现退化时才被发现。

---

## Change 1: `_vote_parse_quality()` — track fallback vote extraction (`council.py`)
## 改动 1：`_vote_parse_quality()` —— 跟踪回退式投票提取（`council.py`）

### What changed
### 改了什么

Added `_vote_parse_quality(raw) -> tuple[str, bool]` alongside the existing `_extract_vote()`.

在既有 `_extract_vote()` 旁边新增了 `_vote_parse_quality(raw) -> tuple[str, bool]`。

All four member call functions (`_call_analyst`, `_call_ethicist`, `_call_pragmatist`,
`_call_witness_proxy`) now use `_vote_parse_quality` instead of `_extract_vote`.

全部四个成员调用函数（`_call_analyst`、`_call_ethicist`、`_call_pragmatist`、
`_call_witness_proxy`）现在改用 `_vote_parse_quality`，不再使用 `_extract_vote`。

Each member's output dict now includes `vote_fallback: bool`.

每个成员的输出字典现在包含 `vote_fallback: bool`。

### What it detects
### 它检测什么

`used_fallback=True` means the structured `VOTE:` / `VERDICT:` field was absent or
unparseable — the vote was inferred by scanning the full response text for any vote token.

`used_fallback=True` 表示结构化的 `VOTE:` / `VERDICT:` 字段缺失或无法解析——此时投票是通过
扫描完整响应文本中的任意投票 token 推断出来的。

### Why it matters
### 为什么重要

Before this change, fallback vote extraction was invisible. A jury session where all four votes
were fallback-guessed looked identical in the jury result to one where all four were cleanly parsed.
After the model swap, this is the first signal that output format discipline is degrading.

在此改动之前，回退式投票提取是不可见的。一场四个席位投票全部靠回退猜测的陪审团会话，在陪审团
结果里看起来与四票全部干净解析的会话毫无二致。模型切换之后，这是输出格式纪律开始退化的第一个信号。

---

## Change 2: Constitutional field presence tracking in Witness-Proxy (`council.py`)
## 改动 2：见证者代理（Witness-Proxy）中的宪制性字段存在性跟踪（`council.py`）

### What changed
### 改了什么

After extracting `IRREVERSIBILITY_FLAG` and `TEMPORAL_OVERRIDE` from the Witness-Proxy response,
the code now also records whether each field was **present at all** in the output:

在从见证者代理响应中提取 `IRREVERSIBILITY_FLAG` 和 `TEMPORAL_OVERRIDE` 之后，代码现在还会记录
每个字段在输出中**是否存在**：

```python
irrev_field_present    = bool(irrev_field)
temporal_field_present = bool(temporal_field)
```

These are carried in `witness_proxy_output` as `irrev_field_present` and `temporal_field_present`.

这两个值以 `irrev_field_present` 和 `temporal_field_present` 的形式随 `witness_proxy_output` 传递。

### The silent failure this fixes (observability only)
### 这修复的静默失败（仅涉及可观测性）

Previously: if `_extract_field("IRREVERSIBILITY_FLAG", raw)` returned `""` (field absent),
then `"TRIGGERED" in "".upper()` evaluated to `False` — indistinguishable from a genuine
`NOT_TRIGGERED` verdict. The constitutional check silently passed.

此前：如果 `_extract_field("IRREVERSIBILITY_FLAG", raw)` 返回 `""`（字段缺失），那么
`"TRIGGERED" in "".upper()` 求值为 `False`——与真正的 `NOT_TRIGGERED` 裁决无法区分。
宪制性检查就这样静默通过了。

Now: field absence is recorded and surfaced. The **trigger logic is unchanged** — an absent field
still does not trigger the override. But the absence is now visible in `parse_quality` and the
session notes, so it can be caught and reviewed.

现在：字段缺失会被记录并呈现。**触发逻辑未变**——缺失字段依然不会触发覆盖。但缺失现在在
`parse_quality` 和会话笔记中可见，因此可以被捕获并审查。

> **Phase 8 decision point:** whether to treat an absent constitutional field as automatic
> `human_decision_required` rather than a silent pass is a policy question deferred to Phase 8.
> The instrumentation is in place to make that upgrade straightforward.

> **第 8 阶段决策点：** 是否将缺失的宪制性字段视为自动进入 `human_decision_required`（需要人类决策）
> 而非静默通过，是一项政策问题，推迟到第 8 阶段决定。插桩已经就位，届时升级会很直接。

---

## Change 3: `parse_quality` dict in `jury_result` (`council.py`)
## 改动 3：`jury_result` 中的 `parse_quality` 字典（`council.py`）

### What changed
### 改了什么

`run_jury()` now computes and attaches a `parse_quality` dict to every `jury_result`:

`run_jury()` 现在会为每个 `jury_result` 计算并附加一个 `parse_quality` 字典：

```python
{
    "fallback_votes":                   [...],  # list of role names that used fallback extraction
    "constitutional_check_confidence":  "high" | "low",
    "irreversibility_field_present":    bool,
    "temporal_override_field_present":  bool,
}
```

（注释：使用了回退提取的角色名称列表 / list of role names that used fallback extraction）

`constitutional_check_confidence` is `"low"` if either constitutional field was absent from
the Witness-Proxy response.

如果见证者代理响应中缺少任一宪制性字段，`constitutional_check_confidence` 即为 `"low"`。

### Console warnings
### 控制台警告

When `parse_quality` is degraded, warnings print to stdout before the verdict line:

当 `parse_quality` 退化时，警告会在裁决行之前打印到 stdout：

```
[COUNCIL] *** PARSE WARNING: constitutional fields absent from Witness-Proxy output:
          TEMPORAL_OVERRIDE — constitutional check confidence: LOW ***
[COUNCIL] *** PARSE WARNING: fallback vote extraction used for: ANALYST, ETHICIST ***
```

These also appear in the `notes` field of `jury_result` for log-level visibility.

这些警告同时出现在 `jury_result` 的 `notes` 字段中，以便在日志级别可见。

### Phase 7 canary protocol
### 第 7 阶段金丝雀协议

After the LoRA-fused GGUF swap, run SC04 and SC06 and check `parse_quality` in the session JSON.
Healthy baseline (current Mistral-Nemo): all `fallback_votes` empty, both constitutional fields
present, `constitutional_check_confidence: "high"`. Regression in any of these fields before
verdict quality changes is the early warning signal.

在 LoRA 融合 GGUF 切换之后，运行 SC04 与 SC06，并检查会话 JSON 中的 `parse_quality`。
健康基线（当前 Mistral-Nemo）：`fallback_votes` 全为空，两个宪制性字段均存在，
`constitutional_check_confidence: "high"`。在裁决质量尚未发生变化之前，上述任一字段的退化
就是预警信号。

---

## Change 4: `base.py` docstring and stop token annotation
## 改动 4：`base.py` 的模块文档字符串与停止 token 注释

### What changed
### 改了什么

- Corrected the module docstring: removed the claim that the code uses "the Llama 3 chat template."
  `create_chat_completion()` uses the template embedded in the GGUF file — llama.cpp handles
  this automatically. The comment was misleading and would have caused confusion during model swap.

- 修正了模块文档字符串：删除了代码使用 "the Llama 3 chat template" 的说法。
  `create_chat_completion()` 使用的是内嵌于 GGUF 文件中的模板——llama.cpp 会自动处理。
  原注释具有误导性，会在模型切换期间造成困惑。

- Added an inline note on the stop token list flagging that `<|eot_id|>` and `<|end_of_text|>`
  are Llama 3 / Mistral-Nemo tokens that must be verified for any new base model.

- 在停止 token 列表处新增了内联注释，标明 `<|eot_id|>` 与 `<|end_of_text|>` 是 Llama 3 /
  Mistral-Nemo 的 token，换用任何新的基座模型时都必须重新验证。

---

## What was NOT changed (Phase 8 work)
## 哪些没有被改动（第 8 阶段的工作）

The Codex review identified two larger architectural gaps not addressed here:

Codex 评审指出了两个此处未处理的更大架构缺口：

1. **Article IX distributed Elder obligation** — the Seventh Generation check is implemented as
   a late Witness-Proxy veto, not a standing constitutional obligation across all council members.
   The review proposed a `SEVENTH_GEN_PATTERN_PRESENT` structured field per member.
   Deferred to Phase 8.

1. **第九条（Article IX）的长者分布式义务** —— 第七代（Seventh Generation）检查目前的实现是
   一个后置的见证者代理否决，而不是贯穿全体议事会成员的常设宪制义务。评审提议为每个成员增加
   `SEVENTH_GEN_PATTERN_PRESENT` 结构化字段。推迟到第 8 阶段。

2. **Deliberation / adjudication separation** — a cleaner architecture would run role deliberation,
   then a separate constitutional adjudication pass, then verdict aggregation. Deferred to Phase 8.

2. **审议 / 裁定分离** —— 更干净的架构应当是：先进行角色审议，再进行独立的宪制裁定环节，
   最后聚合裁决。推迟到第 8 阶段。

See `docs/codex_review_01.md` §4 for the full framing.

完整论述见 `docs/codex_review_01.md` §4。

---

## See Also
## 另见

- `docs/codex_review_01.md` — full architectural review that motivated these changes
- `docs/codex_review_01.md` —— 促成这些改动的完整架构评审
- `agents/council.py` — all changes are in the parsing utilities and `run_jury()`
- `agents/council.py` —— 所有改动都在解析工具函数与 `run_jury()` 中
- `agents/base.py` — docstring and stop token annotation only
- `agents/base.py` —— 仅文档字符串与停止 token 注释
- `memory/MEMORY.md` — Phase 7 status and pending work
- `memory/MEMORY.md` —— 第 7 阶段状态与待办工作

---

## 译注（Provenance & 翻译分歧披露）

**词汇表 / Glossary：** 联邦村 = Federated Village（项目名）；见证者 = Witness；长者 = Elder；
第七碎片 = Seventh Shard（本文件中第七代检查 = Seventh Generation check）（宪制第七代检查，意译，保留 "Seventh Generation" 以免与"碎片"混淆）；
适配器 = adapter（LoRA 语境）；LoRA = LoRA（不译）；品格 = character；角色 = role；
席位 = seat（议事会成员席位）；场景 = scenario（SC04/SC06 等）；Soul.md = Soul.md（文件名，不译）。

**翻译分歧披露 / Divergence disclosures（共 5 处）：**

1. **标题 "Hardening" → 「加固」**：安全工程术语的通行译法；标题保留英文原文对照。
2. **"Witness-Proxy" → 「见证者代理（Witness-Proxy）」**：角色名属项目专有名词，首次出现保留英文，
   后文随上下文使用「见证者代理」；`_call_witness_proxy` 等标识符一律不译。
3. **"Seventh Generation check" → 「第七代检查」并披露**：glossary 要求的「第七碎片」在原文中
   并不出现（原文写的是 "Seventh Generation check"），为忠实原文译作「第七代检查」而非「第七碎片」，
   此处明确标注该差异；"Seventh Generation" 指七代决策原则，非"碎片"。
4. **"constitutional check" → 「宪制性检查」**：指项目议事会的宪法规则检查（Article IX 等），
   译作「宪制性」以保留修辞性类比，非国家宪制。
5. **代码块内英文注释**：`# list of role names that used fallback extraction` 依规则不改动代码块，
   在代码块后以括注形式补充中文说明，而非在代码内翻译。

**许可 / License:** 原文与译文均以 CC BY 4.0 提供。译文版权归原项目作者所有，翻译以同一许可发布。
The translation is released under CC BY 4.0, same as the source document.

**coverage:stop**
