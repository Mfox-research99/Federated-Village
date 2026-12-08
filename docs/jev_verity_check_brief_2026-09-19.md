# Proposed Verity check: Jev passage-support classification

Prepared by Codex, 2026-09-19. Corpus-preparation instructions relayed to Verity at Mike's request; Mike will nudge her to start. No follow-up inference run has started.

## Roles

Verity owns the real-work corpus selection, source capture and initial reference judgments. Codex can run the frozen Jev harness, compute comparisons and inspect implementation. Claude can coordinate the handoff and provide a second reading of contested labels. The roles separate evidence preparation from exposure to Jev's predictions; they do not create independent human ground truth.

## Question

Does Jev correctly identify how a supplied passage relates to a specific claim, sufficiently well to help Verity prioritize her reading?

This tests passage support, not truth in the world. Jev does not search for evidence, establish source reliability or assign TruthMem truthiness. No production memory promotion or automatic rejection follows from its labels.

## Corpus preparation — before seeing Jev outputs

1. Choose 30 claim/passage pairs from recent completed Verity work. Fix and document the selection rule first, such as a reproducible sample from named completed audits. Preserve natural class prevalence; do not select only easy or interesting examples. Record exclusions and unavailable sources.
2. Separately add 10 diagnostic boundary pairs: allegation versus event; promised versus binding authority; correlation versus causation; narrow population versus universal claim; silence versus contradiction. Matched original/modified pairs count as one family and must stay together in later development/test splits. Label this arm constructed, not representative.
3. Capture exact claim and passage text, source URL or local path, document edition/date, page or section, enough neighboring context, and a content hash. A paraphrase or search snippet alone should not substitute for the inspected source. Preserve language, attribution, negation and modality.
4. Freeze each reference judgment, one-sentence rationale and decisive source span before the Jev run. Preserve genuine uncertainty rather than forcing a clean label.

## Labels

- **SUPPORTS:** the passage supports the full claim, including scope, attribution and certainty.
- **PARTIAL:** the passage supports a substantive part, but the claim overstates scope or certainty.
- **CONTRADICTS:** the passage supplies evidence incompatible with the claim.
- **NOT_ADDRESSED:** the passage supplies neither support nor contradiction for the claim.
- **UNCLEAR:** the available passage/context does not permit a reliable relation judgment.

Settle the allegation boundary in the written rubric before inference: an unsubstantiated allegation can support “someone alleged X” without supporting “X happened.” A report of an allegation alone is not automatically PARTIAL support for the event. Preserve any disagreement over this rule; do not resolve it after seeing which answer Jev favors.

## Files

Create a new dated directory under Verity's existing experiment output area. Deliver:

- `cases.jsonl`: one record per pair, `{"id":"opaque-id","state":{"claim":"...","passage":"..."}}`.
- `reference.jsonl`: keyed by the same ID, containing reference label, rationale, source location/hash, family ID, representative/diagnostic arm, and any uncertainty.
- `manifest.json`: scope, sampling rule, exclusions, counts, rubric version, and file hashes.

Keep reference judgments and earlier audit results outside request state. The harness's state allowlist enforces the two input fields, but it cannot remove label leakage already embedded in the supplied prose.

## Execution and review

Run the existing `evidence` recipe unchanged, sequentially, with the <external-evaluation-service> project key explicitly loaded from the Village `.env`. Some running processes still carry the revoked environment key, which overrides the file in the existing loader. Never print or copy the key into an artifact. Store results in a new output file. A 40-case batch is expected to be inexpensive; check estimated input size, stop on errors or unknown costs, and keep spending below the existing $1 pilot envelope.

The CLI defaults to 18 records, so a complete 40-case run must set `--limit 40` or use documented disjoint batches. Use separate result files for repetitions or any revised rubric. Do not overwrite reference files or feed Jev's labels back into them.

Compare representative and constructed arms separately. Report per-class agreement and confusion, false SUPPORTS on unsupported/contradicted claims, uncertainty, latency and reported cost. The evidence recipe currently has no acceptance threshold; do not invent a validated one after looking at this small sample.

Inspect every disagreement and ten fixed-seed sampled agreements. If labels change after adjudication, retain the original label, new label and rationale as separate fields. For disputed cases, ask the second reader for a judgment before revealing which model produced which label. Report remaining disagreements openly.

## Decision

The first outcome is a diagnostic result: where Jev helps and where Verity must read carefully. Forty pairs cannot establish production reliability. Any prompt revision uses a development partition; a later evaluation needs untouched source families. Until then, all cases still receive Verity's normal review. No claims are silently discarded and no TruthMem status is changed by Jev.
