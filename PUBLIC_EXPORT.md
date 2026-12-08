# Public export notes

This repository is a public export of a private research working copy, prepared 2026-12-07.
The sections below say how it differs from the internal record. The original frozen manifests (`*.sha256`, `*SHA256SUMS*`) are kept unchanged as historical records; they attest the **internal** files, so a few of them do not verify against this public copy. The entries affected are listed below.

## 1. Text sanitization (2026-12-07; then applied to every file version in history and to commit messages. Since 2026-12-08 this export is a single commit, see section 4.)

- Absolute home paths (`/Users/<name>/...`) were replaced with `~/...`.
- Private network addresses (private mesh VPN and home-LAN addresses) and the server's public IP were replaced with `<node-ip>`, `<lan-ip>`, `<vps-ip>`.
- A personal email address was replaced with `<email-removed>`.
- All commits carry one author identity (GitHub no-reply address).
- Code paths that the replacement left unexpanded were fixed afterwards (see `tests/test_home_paths.py`).

## 2. Withheld or excluded material

- **Withheld pending a per-study disclosure decision** (kept in the private record, removed from all public history): the murder-panel blind-read keys (`BLIND_READ_KEY_PRIVATE.json`, `BLIND_READ_KEY_ADDENDUM_PRIVATE.json`), the calibration-bank sealed class mappings (`.sealed_classes*.json`, its `.sha256`), `scenarios/calibration_bank/CONDITIONS_KEYS.md`, the charter-matrix and other blind answer keys (`*blind_key*.json`, `*_key.jsonl`), and the Verity v2 `_review/` folder (it records blind-to-case mappings).
  Consequence: `build_blind_read_adjudication.py` and the calibration-bank `classify*.py` scripts cannot be re-run from this repository alone; their published outputs are included.
- **Not included:** model weights and checkpoints (`*.pt`, `*.onnx`, `*.safetensors`, `*.gguf`), third-party repositories and models used by the experiments (`experiments/*/repo/`, `experiments/*/models/`; see each experiment's notes for the upstream source), new log files, `.docx` drafts and `.bak` files from the unpublished working copy, inter-agent relay bodies, backups, the `handover/` package (duplicates of `experiments/`), and `node_modules/`.
- Logs and Word documents that were already part of the published history remain (sanitized as in section 1); the exclusions above applied to newly added files.
- One Word document (`Claude Code and small model test of Witness and Humanist.docx`) is a sanitized copy; its original contained local paths inside the document XML.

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

