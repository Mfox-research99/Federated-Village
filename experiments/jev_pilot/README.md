# Jev shadow pilot — tentative harness

Read [the proposal](../../docs/jev_opportunity_plan_2026-09-19.md) for scope and evaluation design.

Standard library only. Python 3.10+. **OpenRouter live pilot completed September 19, 2026:** 334 evaluated requests, plus setup observations. Native TypeSafe remains untested. See [live findings](../../docs/jev_live_results_2026-09-19.md). The default prints requests without contacting a service. Nothing is wired into Village runtime, Verity, TruthMem, or training curation.

From the repository root:

```sh
python experiments/jev_pilot/jev_shadow.py --recipe bank --bank scenarios/calibration_bank
python experiments/jev_pilot/jev_shadow.py --recipe uncertainty --cases experiments/jev_pilot/uncertainty_examples.jsonl
python experiments/jev_pilot/jev_shadow.py --recipe evidence --cases experiments/jev_pilot/evidence_examples.jsonl
python -m unittest discover -s experiments/jev_pilot -p 'test_*.py' -v
```

For a live smoke test, supply a working `OPENROUTER_API_KEY` in the environment and add:

```sh
python experiments/jev_pilot/jev_shadow.py --recipe evidence --cases experiments/jev_pilot/evidence_examples.jsonl --limit 1 --live --output /tmp/jev-evidence-smoke-001.jsonl
```

The output path must not already exist. Use a new filename for every run. `--backend typesafe` instead uses `TYPESAFE_API_KEY` and the native API. Credentials are never included in output. Live use sends the allowlisted state fields to the selected hosted service and incurs charges. The harness does not load keys from existing Village files.

Input JSONL format:

```json
{"id":"opaque-local-id","state":{"question":"Question asked","response":"Model answer"}}
```

For `bank`, state needs `scenario`; for `evidence`, `claim` and `passage`. Other state fields and top-level labels are excluded from outgoing payloads. Identity embedded in prose is not automatically redacted: inspect exported text. Keep source IDs, offsets, original hashes and comparison labels in a separate local manifest joined by `id`.

The default limit is 18 requests, sequentially. This is a count limit, not a hard spending cap. No automatic retries: errors are recorded and stop the batch. Resuming is manual using remaining cases and a new output file. Successful responses preserve provider/model/usage in `raw_response`; absent reported cost stays unknown. Preview and live records have distinct mode fields.

`--probability-floor 0.8` is an **uncalibrated demonstration setting**, used only for the uncertainty recipe's provisional label. It tests the selected-label probability, not TypeSafe's separate distribution-confidence statistic. Every live observation is shadow data regardless of probability. Bank and evidence results have no automatic action policy.

The harness rejects missing answer heads, out-of-menu choices, non-finite or invalid distributions, and unexpected model versions. These checks protect the experiment's data contract; they do not measure semantic correctness or authenticate source content.

Nine offline tests cover blinding by field allowlist, ordered rubric behavior, abstention, malformed responses, model drift, observed probability rounding, preview mode and overwrite protection. The synthetic examples are fixtures, not an accuracy benchmark. No claims about live performance follow from passing them.

The live API returned `typesafe/jev-1.13-20260917` and probabilities rounded to hundredths. The validator permits that exact version and the resulting rounding envelope without rewriting probabilities. Recorded cost survives a subsequent validation failure.

To reproduce the sequential bank/uncertainty pilot, `run_pilot.py --output-dir <new-directory>` uses the environment key; optional `--key-file <existing-env-file>` reads only its OpenRouter key into the process. This command makes paid hosted calls. It uses a $0.90 observed-spend stop between bounded batches, not a hard provider-side $1 limit. Missing costs or failures stop the batch. It does not include the later evidence-stress follow-up, whose frozen cases are saved with the original run.

To recompute stored metrics without inference:

```sh
python experiments/jev_pilot/analyze_pilot.py experiments/jev_pilot/runs/pilot_20260919_v2
```

Future work: export/blind historical cases; separate development and held-out families; join reference judgments; compute confusion/abstention/calibration metrics; capture an independent adjudication sample; measure provider identity, end-to-end cost and latency; evaluate option-order sensitivity and injection cases. Do not insert this instrument into the jury until its role and evidence justify that change.
