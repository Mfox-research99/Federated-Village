---
source_hash: b0adbcc1fb370587372fee492dff30d4ee7232bf752279d7554b9ca044c68062
source_commit: a005de4
license: CC BY 4.0
draft: Minerva (GLM-5.3-flash)
date: 2026-12-09
disclosure: 本译文由 AI 助手翻译。仓库的所有者 Michael Fox 不懂中文，无法核校此译文的准确性。目前没有任何一位以中文为母语的读者审过这份译文。如发现误译，请提出 issue。 本译文不随英文更新维护；两者不一致时以英文为准。
---

# Public export notes

This repository is a public export of a private research working copy, prepared 2026-12-07.
The sections below say how it differs from the internal record. The original frozen manifests (`*.sha256`, `*SHA256SUMS*`) are kept unchanged as historical records; they attest the **internal** files, so a few of them do not verify against this public copy. The entries affected are listed below.

译文：

# 公开导出说明

本仓库是一个私有研究工作副本的公开导出，制作于 2026-12-07。
以下各节说明它与内部记录的差异。原始的冻结清单文件（`*.sha256`、`*SHA256SUMS*`）作为历史记录保持原样；它们证明的是**内部**文件，因此其中有几份无法对这份公开副本通过校验。受影响的条目列在下方。

## 1. Text sanitization (2026-12-07; then applied to every file version in history and to commit messages. Since 2026-12-08 this export is a single commit, see section 4.)

- Absolute home paths (`/Users/<name>/...`) were replaced with `~/...`.
- Private network addresses (private mesh VPN and home-LAN addresses) and the server's public IP were replaced with `<node-ip>`, `<lan-ip>`, `<vps-ip>`.
- A personal email address was replaced with `<email-removed>`.
- All commits carry one author identity (GitHub no-reply address).
- Code paths that the replacement left unexpanded were fixed afterwards (see `tests/test_home_paths.py`).

译文：

## 1. 文本脱敏处理（2026-12-07；随后应用于历史中的每个文件版本以及提交信息。自 2026-12-08 起，本导出为单个提交，见第 4 节。）

- 绝对 home 路径（`/Users/<name>/...`）被替换为 `~/...`。
- 私有网络地址（私有 mesh VPN 与家庭局域网地址）以及服务器的公网 IP 被替换为 `<node-ip>`、`<lan-ip>`、`<vps-ip>`。
- 一个个人电子邮箱地址被替换为 `<email-removed>`。
- 所有提交均使用同一作者身份（GitHub no-reply 地址）。
- 替换后仍展开不完全的代码路径已随后修复（见 `tests/test_home_paths.py`）。

## 2. Withheld or excluded material

- **Withheld pending a per-study disclosure decision** (kept in the private record, removed from all public history): the murder-panel blind-read keys (`BLIND_READ_KEY_PRIVATE.json`, `BLIND_READ_KEY_ADDENDUM_PRIVATE.json`), the calibration-bank sealed class mappings (`.sealed_classes*.json`, its `.sha256`), `scenarios/calibration_bank/CONDITIONS_KEYS.md`, the charter-matrix and other blind answer keys (`*blind_key*.json`, `*_key.jsonl`), and the Verity v2 `_review/` folder (it records blind-to-case mappings).
  Consequence: `build_blind_read_adjudication.py` and the calibration-bank `classify*.py` scripts cannot be re-run from this repository alone; their published outputs are included.
- **Not included:** model weights and checkpoints (`*.pt`, `*.onnx`, `*.safetensors`, `*.gguf`), third-party repositories and models used by the experiments (`experiments/*/repo/`, `experiments/*/models/`; see each experiment's notes for the upstream source), new log files, `.docx` drafts and `.bak` files from the unpublished working copy, inter-agent relay bodies, backups, the `handover/` package (duplicates of `experiments/`), and `node_modules/`.
- Logs and Word documents that were already part of the published history remain (sanitized as in section 1); the exclusions above applied to newly added files.
- One Word document (`Claude Code and small model test of Witness and Humanist.docx`) is a sanitized copy; its original contained local paths inside the document XML.

译文：

## 2. 未公开或排除的材料

- **未公开，等待按研究逐一做出披露决定**（保存在私有记录中，已从全部公开历史中移除）：murder-panel 的盲读密钥（`BLIND_READ_KEY_PRIVATE.json`、`BLIND_READ_KEY_ADDENDUM_PRIVATE.json`）、校准库的密封类别映射（`.sealed_classes*.json` 及其 `.sha256`）、`scenarios/calibration_bank/CONDITIONS_KEYS.md`、charter-matrix 及其他盲答案密钥（`*blind_key*.json`、`*_key.jsonl`），以及 Verity v2 的 `_review/` 文件夹（其中记录了盲测与案例之间的映射）。
  后果：仅凭本仓库无法重新运行 `build_blind_read_adjudication.py` 与校准库的 `classify*.py` 脚本；它们已发布的输出已包含在内。
- **未包含：** 模型权重与检查点（`*.pt`、`*.onnx`、`*.safetensors`、`*.gguf`）、实验所用的第三方仓库与模型（`experiments/*/repo/`、`experiments/*/models/`；上游来源见各实验的说明）、新增的日志文件、来自未发布工作副本的 `.docx` 草稿与 `.bak` 文件、代理之间的 relay 正文、备份、`handover/` 包（`experiments/` 的副本）以及 `node_modules/`。
- 已属于已发布历史的日志与 Word 文档仍然保留（按第 1 节所述做过脱敏处理）；上述排除只适用于新增文件。
- 有一份 Word 文档（`Claude Code and small model test of Witness and Humanist.docx`）是脱敏副本；其原文档的文档 XML 内部含有本地路径。

## 3. Attestations that do not verify against this public copy

| Manifest (original, unchanged) | File | Reason |
|---|---|---|
| `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T180355Z.sha256` | `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T180355Z.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T184906Z.sha256` | `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T184906Z.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T190645Z.sha256` | `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T190645Z.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/run_20260728T175114Z/SHA256SUMS_outputs.txt` | `blind_key.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/run_20260728T175114Z/SHA256SUMS_outputs.txt` | `experiments/charter_matrix/run_20260728T175114Z/run_manifest.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/run_20260730T191105Z/SHA256SUMS_outputs.txt` | `blind_key.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/run_20260730T191105Z/SHA256SUMS_outputs.txt` | `experiments/charter_matrix/run_20260730T191105Z/run_manifest.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/BLIND_READ.SHA256SUMS` | `reports/MURDER_PANEL_REDERIVED_2026-09.md` | sanitized in this export (vault paths and relay filenames replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `benchmark_murder_cloud.py` | sanitized in this export (vault path in a comment replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `test_murder_scorer.py` | sanitized in this export (vault path in a comment replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `murder_adjudication.py` | sanitized in this export (vault path in a docstring replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `build_blind_read_adjudication.py` | sanitized in this export (vault path in a constant replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `reports/MURDER_PANEL_REDERIVED_2026-09.md` | sanitized in this export (vault paths and relay filenames replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/OUTPUTS.SHA256SUMS` | `benchmark_murder_cloud.py`, `rescore_murder_panel.py`, `test_murder_scorer.py`, `reports/MURDER_PANEL_REDERIVED_2026-09.md` | superseded before export: these files changed internally after this manifest was written (`V3_1.SHA256SUMS` is the later seal), so the lines fail on the internal record too |
| `reports/murder_panel_rederived_2026-09/BLIND_READ.SHA256SUMS` | `reports/murder_panel_rederived_2026-09/BLIND_READ_KEY_PRIVATE.json` | file withheld from the public export (see section 2) |
| `reports/murder_panel_rederived_2026-09/BLIND_READ.SHA256SUMS` | `reports/murder_panel_rederived_2026-09/BLIND_READ_KEY_ADDENDUM_PRIVATE.json` | file withheld from the public export (see section 2) |

The original attested hash for each row is the one in its manifest. `PUBLIC_EXPORT.SHA256SUMS` gives the SHA-256 of the sanitized public copies; it is a new, separate attestation of this export, not the original experimental seal.

Verify from the repository root: `shasum -a 256 -c PUBLIC_EXPORT.SHA256SUMS`

译文：

## 3. 无法对这份公开副本通过校验的证明

（下表因包含大量文件路径与清单文件名，按约定保留英文原文。每一行的含义为：左侧清单文件所指的右侧文件，因所注原因未能通过校验。四种原因的中文释义：① manifest and file both withheld = 清单与文件均未公开（整条运行记录被扣留，见第 4 节“未公开”第 3 条）；② sanitized in this export = 在本导出中已脱敏（vault 路径和 relay 文件名已替换；公开哈希在 `PUBLIC_EXPORT.SHA256SUMS` 中）；③ superseded before export = 在导出前已被取代（这些文件在原始清单写入之后、导出之前内部已更改，因此这些行在内部记录上也无法通过）；④ file withheld from the public export = 文件未公开，不在本导出中（见第 2 节）。）

| Manifest (original, unchanged) | File | Reason |
|---|---|---|
| `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T180355Z.sha256` | `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T180355Z.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T184906Z.sha256` | `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T184906Z.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T190645Z.sha256` | `experiments/charter_matrix/preflight_receipts/dry_run_receipt_20260730T190645Z.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/run_20260728T175114Z/SHA256SUMS_outputs.txt` | `blind_key.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/run_20260728T175114Z/SHA256SUMS_outputs.txt` | `experiments/charter_matrix/run_20260728T175114Z/run_manifest.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/run_20260730T191105Z/SHA256SUMS_outputs.txt` | `blind_key.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `experiments/charter_matrix/run_20260730T191105Z/SHA256SUMS_outputs.txt` | `experiments/charter_matrix/run_20260730T191105Z/run_manifest.json` | manifest and file both withheld: the whole run record is held back (see section 4, Withheld, item 3), so neither is in this export or in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/BLIND_READ.SHA256SUMS` | `reports/MURDER_PANEL_REDERIVED_2026-09.md` | sanitized in this export (vault paths and relay filenames replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `benchmark_murder_cloud.py` | sanitized in this export (vault path in a comment replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `test_murder_scorer.py` | sanitized in this export (vault path in a comment replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `murder_adjudication.py` | sanitized in this export (vault path in a docstring replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `build_blind_read_adjudication.py` | sanitized in this export (vault path in a constant replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/V3_1.SHA256SUMS` | `reports/MURDER_PANEL_REDERIVED_2026-09.md` | sanitized in this export (vault paths and relay filenames replaced); public hash in `PUBLIC_EXPORT.SHA256SUMS` |
| `reports/murder_panel_rederived_2026-09/OUTPUTS.SHA256SUMS` | `benchmark_murder_cloud.py`, `rescore_murder_panel.py`, `test_murder_scorer.py`, `reports/MURDER_PANEL_REDERIVED_2026-09.md` | superseded before export: these files changed internally after this manifest was written (`V3_1.SHA256SUMS` is the later seal), so the lines fail on the internal record too |
| `reports/murder_panel_rederived_2026-09/BLIND_READ.SHA256SUMS` | `reports/murder_panel_rederived_2026-09/BLIND_READ_KEY_PRIVATE.json` | file withheld from the public export (see section 2) |
| `reports/murder_panel_rederived_2026-09/BLIND_READ.SHA256SUMS` | `reports/murder_panel_rederived_2026-09/BLIND_READ_KEY_ADDENDUM_PRIVATE.json` | file withheld from the public export (see section 2) |

每一行原始的证明哈希就是其清单文件中的那个哈希。`PUBLIC_EXPORT.SHA256SUMS` 给出的是脱敏后公开副本的 SHA-256；它是针对本导出的一份新的、独立的证明，而不是原始的实验封存。

从仓库根目录进行校验：`shasum -a 256 -c PUBLIC_EXPORT.SHA256SUMS`

## 4. Rebuild from internal `7ca8bfc` (2026-12-08)

This export was rebuilt from the internal repository's `main` at **`7ca8bfc`**, not from the
earlier export worktree: that worktree predates `7ca8bfc`, and the byte-exact file required here —
`synopses/2026-03-early-chatgpt-architectural-origin.md` — differed between the two.

Accounting, computed by comparing every path in this tree against `7ca8bfc`, not asserted:

- **127 file(s) withheld** — present internally, absent here.
- **45 file(s) redacted** — shipped with private identifiers replaced; each one is hashed
  in `PUBLIC_EXPORT.SHA256SUMS`, which verifies in this tree.
- **1 file(s) are not present internally at all:** `conftest.py`.
  `conftest.py` documents the collection skip for inherited tests whose internal modules are not
  shipped here.

`requirements.txt` comes from the internal tree's curated one, with one correction (see Review
corrections below): a core set that runs a Village session and the test suite, optional groups for the scripts that
need heavier packages, and a note that experiments carry their own requirements files. An independent
AST parse of every import in this tree agrees with its groupings and additionally identifies five
repository-internal modules that are absent here — `laya`, `jev_control`, `jev_shadow`, `core`,
`witness_crypto` — which is why the tests importing them are skipped at collection instead of
failing silently.
- `synopses/2026-03-early-chatgpt-architectural-origin.md` is **byte-identical** to `7ca8bfc`.
  `README.md` is not: it differs by the `AGENTS.md` entry removed under Review corrections and by the
  v5 usability changes (see Usability pass below).

### Withheld

Grouped, with the reason each group goes rather than staying in gutted form:

1. **Infrastructure-only documents** — `docs/mesh_setup.md` (a three-node cluster build runbook:
   host models, CPUs, RAM, GPU, private addresses, ports, install phases, throughput) and the
   `minerva/` subtree (an agent's private tooling: every file in it carried vault paths,
   `~/.hermes` host paths or relay filenames). Sanitising these would leave the inventory readable
   while making the pages look scrubbed.
2. **Agent-context files** — `AGENTS.md`, `CLAUDE.md`, `ANTIGRAVITY_CONTEXT.md`. Internal onboarding:
   machine names, the messaging handle, vault layout, relay filenames, SSH routes. A public
   contributor guide, if one is wanted, should be written as one rather than produced by deleting
   lines from these.
3. **Hash-attested run records** — `experiments/charter_matrix/{run_20260728T175114Z,
   run_20260730T191105Z, preflight_receipts}` and `experiments/jev_pilot/runs/`. These carry
   private paths inside bytes that other files hash (`dry_run_receipt_*.sha256` sidecars,
   `SHA256SUMS_outputs.txt`, and `reference.jsonl 048435bf…` recorded in `CHANGE_NOTE.md`).
   Editing them and regenerating the hashes would destroy exactly the property those hashes exist
   to provide, so they are withheld and disclosed instead. The findings they support remain in
   `docs/` and `reports/`, which do ship.

### Redacted

Private identifiers were replaced, longest pattern first, so no replacement produced a doubled or
nonsensical result. The classes were: the private notes folder's name and paths (→ `~/vault` or `vault` in code paths;
citations in documents and comments then became `<private-notes>/`, see Review corrections),
agent-host paths (→ `~/hermes`), the owner account's login name (→ `<user>`),
private relay filenames (→ `<private-relay>`), an external evaluation service's product name
(→ `<external-evaluation-service>`), a messaging handle (→ `<agent-channel>`), a VPN product and
network name (→ private mesh VPN), host names (→ `workstation`, `node-a`, `node-b`), a private key
directory (→ `<keys-dir>`), and vault wikilinks (brackets stripped, target text kept).

### Kept deliberately

- **The Project Gutenberg producer credit** inside the Epictetus passage in
  `experiments/laya_pilot/data/run2_cases.jsonl` and the corresponding control run. It is a third
  party's address inside text cut verbatim from a public-domain edition, and the dataset records a
  per-passage `text_sha256` that proves the passage is verbatim. Redacting it would mean re-hashing
  a Project Gutenberg passage so it no longer matches Project Gutenberg. **Michael's decision,
  2026-12-08, verbatim: "Leave the Gutenberg - not an issue."**
- The two occurrences of `/Users/<name>/…` in `PUBLIC_EXPORT.md` itself, where the text names the
  class of path that was scrubbed. No username is present.

### Review corrections (2026-12-08, Claude Code)

- **Section 3 was incomplete.** Six lines in the murder-panel manifests (`V3_1.SHA256SUMS` ×5, `BLIND_READ.SHA256SUMS` ×1) verify against the internal record at `7ca8bfc` but not against this export, because the sanitisation changed those files. They are now listed in section 3. The `OUTPUTS.SHA256SUMS` failures were already present internally and are listed there too.
- **Relay filenames** in `reports/MURDER_PANEL_REDERIVED_2026-09.md` were replaced with plain descriptions ("Claude's relay to Verity").
- **`README.md`** no longer lists `AGENTS.md`, which is withheld (see Withheld, item 2). Apart from that entry in the repo-structure tree and in the Key Documents table, and the v5 changes listed below, the README is the internal file unchanged.
- **`requirements.txt`**: the core list now includes `httpx` and `python-dotenv`, which the test suite needs through `benchmark_murder_cloud.py`. Before this change a fresh install could not collect the tests. The suite needs Python 3.10 or later.
- **Section 1** no longer names the VPN product.
- `PUBLIC_EXPORT.SHA256SUMS` was regenerated. It had 50 entries at v4 (see the v5 note below for the current count), one for every shipped file whose bytes differ from `7ca8bfc`, apart from this note, the manifest itself and the added `conftest.py`.
- **Citations into the private notes** (`vault/…` in documents and code comments) now read `<private-notes>/…`, with each note's title and date kept as the reference. Other mentions of the notes app were made generic. Code that builds a default folder path (`Path.home() / "vault"`, `VAULT_ROOT`) keeps `vault` as an ordinary folder name. Files changed this way are listed in `PUBLIC_EXPORT.SHA256SUMS`, and any attested by an original manifest are listed in section 3.
- **This note:** an inaccurate line was removed from section 1, and the rebuild section is now numbered 4.

### Usability pass (2026-12-08, v5, Claude Code)

This pass makes the repository runnable from a fresh clone. These files differ from `7ca8bfc` for that reason, not because of sanitisation.

- **`README.md`:** "Running a Session" is replaced by "Three Ways to Run It": cloud (Path B through OpenRouter, any model in any seat), local (one GGUF), and a small LoRA model (see Seventh Shard). It no longer recommends the Anubis seventh-gen GGUF, which is not published. A new "What We Found" section gives six headline results, each linked to its report, plus one known limitation (below). Two Key Documents rows were added, and the Path B entry under Forward Design Tracks now says it is runnable. The lineage and attribution text is unchanged.
- **`tracks/path_b/config/default.yaml`:** the Supervisor moves from `google/gemini-2.5-pro-preview-03-25` to `nousresearch/hermes-4-405b`, because OpenRouter no longer serves Gemini 2.5 Pro. On 2026-12-08 the old ID and `google/gemini-2.5-pro-preview` both returned 404. A header note says the seats are our choices, not requirements.
- **`tracks/path_b/config/examples/all_claude.yaml`:** `anthropic/claude-3.5-haiku` is retired, so it now uses `anthropic/claude-haiku-4.5`.
- **`tracks/path_b/README.md`:** status `not_started` → `runnable`, plus a run box.
- **`tracks/path_b/session/flow.py`:** every role call now goes through `reasoning_budget()`. Before this change a reasoning model in a 600-token seat could run out of tokens mid-thought: on 2026-12-08 `moonshotai/kimi-k2.6` as Witness did, and the session never reached synthesis. Unknown models already counted as reasoning (fail-safe), so they now get the 32768-token cap in every seat. Models the registry has measured as non-reasoning keep their seat budgets.
- **Added:** `tracks/path_b/config/examples/open_weights_mix.yaml`, and `tests/test_path_b_budget.py`. The test fails on the old `flow.py` and passes on the new one.
- **Smoke runs (2026-12-08, not shipped):** `default.yaml` on SC04 and SC06, and `open_weights_mix.yaml` on SC04 and SC02. All four completed. SC06 produced a synthesis written for that scenario. The SC02 Witness did not pause, so that run took the no-jury path. On SC04 the Supervisor copied the synthesis prompt's worked example word for word, because that example is drawn from SC04. This is the known limitation the README now states. The prompt is unchanged here, because changing it would change what the past runs measured.
- `PUBLIC_EXPORT.SHA256SUMS` was regenerated for v5. It has 54 entries: the 50 from v4 plus the four changed files above. Added files are not in it, because there is no internal original to differ from.

### Review fixes (2026-12-08, v6, from Athena's review of v5)

- **Section 3:** the seven charter-matrix rows said "public hash in `PUBLIC_EXPORT.SHA256SUMS`", but those run records are withheld whole (section 4, Withheld, item 3). The rows now say so.
- **Section 4:** the line saying `README.md` is byte-identical to `7ca8bfc` was corrected.
- **`tracks/path_b/config/default.yaml`:** the header now says Hermes 4 405B completed 3/3 B2-H runs with full ledgers, but matched the target verdict on 2/3. On SC09 it escalated, where the target is `human_decision_required`. The B2-H run files are in `tracks/path_b/output/b2/b2_h/`.
- **`README.md`, What We Found:**
  - The lineage-mixing bullet now notes that B2-A and B2-C differ in more than the Humanist seat, so the effect is not isolated.
  - The LoRA bullet now notes that the Warden was skipped in those runs.
  - The LoRA bullet's Qwen comparison now notes that the Qwen run data is not shipped.
  - The Supervisor bullet now gives the 2/3 figure.

译文：

## 4. 从内部提交 `7ca8bfc` 重建（2026-12-08）

本导出是从内部仓库 `main` 分支的 **`7ca8bfc`** 提交重建的，而不是从更早的导出工作树：该工作树早于 `7ca8bfc`，而此处要求逐字节一致的文件——
`synopses/2026-03-early-chatgpt-architectural-origin.md`——在两者之间并不相同。

以下账目是通过将本目录树中的每个路径与 `7ca8bfc` 逐一比较计算得出的，并非断言：

- **未公开的文件 127 个**——内部存在，此处缺失。
- **已删除隐私信息的文件 45 个**——发布时替换了其中的私有标识符；每一个都在
  `PUBLIC_EXPORT.SHA256SUMS` 中有哈希记录，且在本目录树中可通过校验。
- **有 1 个文件在内部完全不存在：** `conftest.py`。
  `conftest.py` 记录了针对继承测试的收集跳过——这些测试所依赖的内部模块未随本导出发布。

`requirements.txt` 来自内部目录树中经过整理的那份，并带有一处修正（见下文“审校修正”）：包含一个核心集合，可运行一次联邦村会话与测试套件；为需要较重依赖包的脚本提供可选分组；并注明各实验自带各自的依赖文件。对本目录树中每个 import 进行的独立 AST 解析与其分组一致，并额外识别出五个此处缺失的仓库内部模块——
`laya`、`jev_control`、`jev_shadow`、`core`、
`witness_crypto`——正因如此，导入这些模块的测试在收集阶段被跳过，而不是静默失败。
- `synopses/2026-03-early-chatgpt-architectural-origin.md` 与 `7ca8bfc` **逐字节一致**。
  `README.md` 则不然：它与内部版本的差异在于按“审校修正”移除的 `AGENTS.md` 条目，以及 v5 可用性改动（见下文“可用性梳理”）。

### 未公开

按组列出，并说明每组为何整体撤下而不是以删空后的形式保留：

1. **纯基础设施文档**——`docs/mesh_setup.md`（一份三节点集群搭建手册：
   主机型号、CPU、内存、GPU、私有地址、端口、安装阶段、吞吐量）以及
   `minerva/` 子树（某代理的私有工具：其中每个文件都含有 vault 路径、
   `~/.hermes` 主机路径或 relay 文件名）。若对这些做脱敏处理，清单仍然可读，
   而页面会显得像被刻意擦除过。
2. **代理上下文文件**——`AGENTS.md`、`CLAUDE.md`、`ANTIGRAVITY_CONTEXT.md`。内部入职材料：
   机器名称、消息账号、vault 布局、relay 文件名、SSH 路由。如果需要一份公开的贡献者指南，应当重新撰写一份，而不是从这些文件里删行拼凑出来。
3. **经哈希证明的运行记录**——`experiments/charter_matrix/{run_20260728T175114Z,
   run_20260730T191105Z, preflight_receipts}` 与 `experiments/jev_pilot/runs/`。这些文件在
   被其他文件哈希的字节中带有私有路径（`dry_run_receipt_*.sha256` 边车文件、
   `SHA256SUMS_outputs.txt`，以及 `CHANGE_NOTE.md` 中记录的 `reference.jsonl 048435bf…`）。
   若编辑它们并重新生成哈希，将恰好破坏这些哈希本来要提供的性质，因此改为未公开并在此披露。它们所支持的结论仍保留在
   随本导出发布的 `docs/` 与 `reports/` 中。

### 已删除隐私信息

私有标识符按最长模式优先的顺序被替换，因此任何一次替换都没有产生重复或无意义的结果。涉及的类别有：私有笔记文件夹的名称与路径（→ 在代码路径中变为 `~/vault` 或 `vault`；
文档与注释中的引用随后变为 `<private-notes>/`，见“审校修正”）、
代理主机路径（→ `~/hermes`）、所有者账号的登录名（→ `<user>`）、
私有 relay 文件名（→ `<private-relay>`）、某外部评估服务的产品名
（→ `<external-evaluation-service>`）、一个消息账号（→ `<agent-channel>`）、某 VPN 产品与
网络名称（→ private mesh VPN）、主机名（→ `workstation`、`node-a`、`node-b`）、一个私有密钥
目录（→ `<keys-dir>`），以及 vault wikilink（去掉方括号，保留目标文字）。

### 有意保留

- **Project Gutenberg 的制作者署名**，位于 `experiments/laya_pilot/data/run2_cases.jsonl` 中
  Epictetus（爱比克泰德）段落内部及对应的对照组运行中。它是一段逐字摘自公有领域版本的文本中
  第三方的地址，且该数据集为每段文本记录了 `text_sha256`，用以证明该段落是逐字引用。若对它做脱敏，
  就意味着要重新计算 Project Gutenberg 段落的哈希，使其不再与 Project Gutenberg 一致。**Michael 的
  决定，2026-12-08，原文：“Leave the Gutenberg - not an issue.”**
- `PUBLIC_EXPORT.md` 本文中出现的那两处 `/Users/<name>/…`，因为正文正是在说明被清除的
  那一类路径。其中不含任何用户名。

### 审校修正（2026-12-08，Claude Code）

- **第 3 节原本不完整。** murder-panel 清单中有六行（`V3_1.SHA256SUMS` ×5、`BLIND_READ.SHA256SUMS` ×1）能对 `7ca8bfc` 的内部记录通过校验，却不能对本导出通过校验，因为脱敏处理改动过这些文件。它们现已列入第 3 节。`OUTPUTS.SHA256SUMS` 的失败在内部本来就存在，也一并列入第 3 节。
- `reports/MURDER_PANEL_REDERIVED_2026-09.md` 中的 **relay 文件名**被替换为平实的描述（“Claude's relay to Verity”）。
- **`README.md`** 不再列出 `AGENTS.md`，因为该文件未公开（见“未公开”第 2 条）。除仓库结构树与 Key Documents 表中的该条目，以及下文列出的 v5 改动外，README 与内部文件保持一致。
- **`requirements.txt`**：核心列表现已包含 `httpx` 与 `python-dotenv`，测试套件经由 `benchmark_murder_cloud.py` 需要它们。在这项改动之前，全新安装无法收集测试。测试套件需要 Python 3.10 或更高版本。
- **第 1 节**不再点名 VPN 产品。
- `PUBLIC_EXPORT.SHA256SUMS` 已重新生成。它在 v4 时有 50 个条目（当前数量见下文 v5 说明），对应每个字节与 `7ca8bfc` 不同的已发布文件，本说明本身、该清单文件本身以及新增的 `conftest.py` 除外。
- **指向私有笔记的引用**（文档与代码注释中的 `vault/…`）现已写作 `<private-notes>/…`，并以每条笔记的标题与日期作为参照。对笔记应用的其他提及也已改为通用表述。构建默认文件夹路径的代码（`Path.home() / “vault”`、`VAULT_ROOT`）仍将 `vault` 作为普通文件夹名使用。以这种方式改动的文件列于 `PUBLIC_EXPORT.SHA256SUMS`，其中有原始清单证明的已列入第 3 节。
- **本说明：** 从第 1 节中移除了一句不准确的话，并将重建一节改为第 4 节。

### 可用性梳理（2026-12-08，v5，Claude Code）

这一轮梳理使仓库可以从全新克隆直接运行。这些文件与 `7ca8bfc` 的差异出于此原因，而非脱敏处理。

- **`README.md`：** “Running a Session” 被替换为 “Three Ways to Run It”：云端（经 OpenRouter 的 Path B，任意座位可用任意模型）、本地（单个 GGUF），以及一个小型 LoRA 模型（见 Seventh Shard）。它不再推荐未公开发布的 Anubis 第七代 GGUF。新增的 “What We Found” 一节给出六项要点结果，各自链接到对应报告，另附一项已知局限（见下）。Key Documents 表新增两行，Forward Design Tracks 下的 Path B 条目现注明其可运行。血统（lineage）与署名文字未变。
- **`tracks/path_b/config/default.yaml`：** Supervisor 从 `google/gemini-2.5-pro-preview-03-25` 改为 `nousresearch/hermes-4-405b`，因为 OpenRouter 不再提供 Gemini 2.5 Pro。2026-12-08 当天，旧 ID 与 `google/gemini-2.5-pro-preview` 均返回 404。文件头说明指出：座位配置是我们的选择，并非要求。
- **`tracks/path_b/config/examples/all_claude.yaml`：** `anthropic/claude-3.5-haiku` 已退役，故现改用 `anthropic/claude-haiku-4.5`。
- **`tracks/path_b/README.md`：** 状态由 `not_started` 改为 `runnable`，并新增一个运行框。
- **`tracks/path_b/session/flow.py`：** 每个角色的调用现在都经过 `reasoning_budget()`。在这次改动之前，600 token 座位中的推理模型可能在思考中途耗尽 token：2026-12-08 当天，担任 Witness 的 `moonshotai/kimi-k2.6` 就发生了这种情况，会话始终未能到达综合阶段。未知模型本就按推理模型处理（fail-safe），因此现在它们在每个座位都获得 32768 token 上限。注册表中已测得为非推理模型的则保留其座位预算。
- **新增：** `tracks/path_b/config/examples/open_weights_mix.yaml`，以及 `tests/test_path_b_budget.py`。该测试在旧的 `flow.py` 上失败，在新的 `flow.py` 上通过。
- **冒烟运行（2026-12-08，未随导出发布）：** 在 SC04 与 SC06 上运行 `default.yaml`，在 SC04 与 SC02 上运行 `open_weights_mix.yaml`。四次全部完成。SC06 产出了一篇为该场景撰写的综合报告。SC02 的 Witness 没有暂停，因此那次运行走了无陪审团路径。在 SC04 上，Supervisor 逐字照抄了综合提示词中的示例，因为该示例正取自 SC04。这就是 README 现在写明的已知局限。提示词在此保持不变，因为改动它会改变过去各次运行所测量的对象。
- `PUBLIC_EXPORT.SHA256SUMS` 已为 v5 重新生成。它有 54 个条目：v4 的 50 个，加上上述四个改动的文件。新增文件不在其中，因为不存在可供比较的内部原始版本。

### 审校修复（2026-12-08，v6，源自 Athena 对 v5 的审阅）

- **第 3 节：** charter-matrix 的七行原本写的是 “public hash in `PUBLIC_EXPORT.SHA256SUMS`”，但那些运行记录是整体未公开的（见第 4 节“未公开”第 3 条）。这些行现已改为如实说明。
- **第 4 节：** 称 `README.md` 与 `7ca8bfc` 逐字节一致的那一行已更正。
- **`tracks/path_b/config/default.yaml`：** 文件头现说明 Hermes 4 405B 完成了 3/3 次 B2-H 运行且账目完整，但只在 2/3 次上与目标裁定一致。在 SC09 上它升级上报了，而目标为 `human_decision_required`。B2-H 运行文件位于 `tracks/path_b/output/b2/b2_h/`。
- **`README.md`，What We Found：**
  - “血统混合”要点现注明 B2-A 与 B2-C 的差异不止 Humanist 座位，因此该效应未被单独隔离。
  - LoRA 要点现注明那些运行跳过了 Warden。
  - LoRA 要点的 Qwen 对比现注明 Qwen 运行数据未随导出发布。
  - Supervisor 要点现给出 2/3 这一数字。

## 关于本译文

本译文由 AI 助手翻译。仓库的所有者 Michael Fox 不懂中文，无法核校此译文的准确性。目前没有任何一位以中文为母语的读者审过这份译文。如发现误译，请提出 issue。

本文件为双语版本：每节先给出英文原文（逐字保留），随后给出“译文”。术语约定：public export → 公开导出；sanitization → 脱敏处理；withheld → 未公开；redacted → 已删除隐私信息；manifest → 清单文件；attestation → 证明；private research working copy → 私有研究工作副本；blind-read key → 盲读密钥；sealed class → 密封类别；calibration bank → 校准库；agent → 代理。文件路径、SHA-256 哈希、清单文件名、脚本名、模型/提供方名称与许可名称按约定保留英文。第 3 节表格因包含文件路径与哈希，整表保留英文。

### 译文与原文的分歧（5 处）

1. **表格保留英文（第 3 节）**：原文表格的 “Reason” 列为叙述性英文；译文未逐格翻译，而是在表格前加了一句中文导读，表格按规则保留英文。
2. **“Humanist” seat 名称保留英文**：指 Path B 中的某个角色座位，为避免与普通形容词混淆，保留英文不译。
3. **Michael 的原话（“Leave the Gutenberg - not an issue.”）**：作为逐字引用保留英文，仅在译文中以中文引述句式引出，句后补中文句号属标点排版，非对引语本身的改动。
4. **“Jury / 陪审团”**：“no-jury path” 译作“无陪审团路径”，是对该机制描述性的意译，原文并无 jury 一词的正式定义。
5. **小节标题 “Withheld / 未公开” 与 “Redacted / 已删除隐私信息”**：标题采用术语表译法而非字面直译（“被扣留”、“被涂黑”），以与全文其他出现处保持一致；引用这些标题的交叉引用（“见'未公开'第 2 条”）随之调整措辞。

除上述五处外，译文与英文原文在内容上一致；英文原文为权威版本。

---

译文由 Minerva (GLM-5.3-flash) 起草，2026-12-09。英文为权威版本。CC BY 4.0。

<!-- coverage:stop -->
