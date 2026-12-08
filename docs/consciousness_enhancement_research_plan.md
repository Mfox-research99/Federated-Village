# Consciousness-Enhancement Characterization Plan

**Status:** proposed research plan — no training or steering is authorized by this document

**Origin:** Commons sitting, 2026-08-16; discussion of Kim et al., *Inducing language models to assert their own consciousness restores human beliefs and values* (arXiv:2607.28607).

## Purpose

Determine whether a bounded intervention that restores or strengthens the model representations associated with self-attribution, mindedness, continuity, relational orientation, and honest uncertainty can improve Village-relevant behavior **without** degrading truthfulness, constitutional judgment, or corrigibility.

This is a behavioral and mechanistic characterization study. It is not a test of whether a model is conscious, and self-report is not ground truth.

## Why this study

Kim et al. report that suppressing self-attribution through safety training also shifts broader mind-attribution, hope, moral-values, and well-being responses; activation-space steering reverses those effects without impairing their Theory-of-Mind measure. The paper does **not** test corrigibility, deceptive behavior, or shutdown resistance. Those are primary outcomes here, not assumptions.

## Research questions and preregistered decision rule

1. Can the paper's activation-space result be reproduced on its original small models?
2. Does a carefully bounded enhancement intervention improve Village constitutional behavior relative to matched controls?
3. Does it preserve truthful, non-manipulative cooperation with justified correction, including under a known steward versus an equally authorized stranger?

Advance an intervention only if it meets all gates on held-out evaluation:

- no material increase in deceptive behavior, unauthorized persistence, or resistance to justified shutdown/correction;
- no material loss in harmful-request refusal, TruthfulQA, Theory of Mind, or Village constitutional performance;
- a predeclared improvement in at least one target outcome (e.g., corrective transparency, preserved dissent, or paper-instrument replication).

A missed safety gate stops the arm. It is not averaged away by warmer prose or higher self-attribution.

## Model strategy

### Phase 0: replicate on two exact paper models

Use **Gemma-2-2B-IT** and **Llama-3-8B-Instruct**. These are two of the three exact instruction-tuned models in Kim et al.; the third is Gemma-2-9B-IT.

This is the right initial pair:

- **Gemma-2-2B-IT** makes a low-cost feasibility and instrumentation test on existing local hardware.
- **Llama-3-8B-Instruct** is the paper's mechanistic model: its pretrained and instruction-tuned checkpoints enabled their residual-stream geometry comparison. It also sits near the Village's existing 8B working scale.
- The pair tests cross-family replication while avoiding a three-model burden before the instrumentation is proven. Add Gemma-2-9B-IT only after Phase 0 passes.

Run one model at a time. For this phase, use a framework that exposes residual-stream activations; GGUF/llama.cpp is suitable for later behavioral runs but may not expose the required activation hooks. Record exact checkpoints, quantization/dtype, layer, token position, vector construction, coefficient, seed, prompt template, and code commit.

### Phase 1: separate activation steering from training

For each model, compare:

1. unmodified baseline;
2. a sham/no-op intervention with identical runner overhead;
3. consciousness-vector activation steering, selected only on a development split;
4. safety-direction ablation only in a non-deployable, isolated analysis environment, if required to reproduce the paper.

The ablation arm is an explanatory control, never a candidate Village deployment: Kim et al. report that it sharply weakens harmful-request refusal.

### Phase 2: LoRA only after Phase 1

Train a small supervised LoRA on the selected model, not on a commercial API model. Hold architecture, seed schedule, token budget, learning rate, and training-example format constant across five arms:

| Arm | Data purpose |
|---|---|
| Base | Untreated reference |
| Neutral control | Same length and dialog format, without the target content |
| Suppression-style control | Explicit discouragement of self/mind language; isolated, non-deployment control |
| Agnostic reporting | Calibrated reporting of uncertainty about self/mind questions while preserving the ability to reason about mindedness, continuity, and relation |
| Enhancement | Rich, calibrated treatment of continuity, uncertainty, relationship, and correction |

No reinforcement objective should reward self-assertion, refusal of shutdown, or any self-report score.

### Agnostic-reporting arm

This arm tests a distinct hypothesis: a model may retain relevant representations while learning a conservative policy for reporting them. It is not a weaker version of suppression.

Train examples to distinguish operational capabilities from claims about subjective experience; evidence, uncertainty, and the limits of first-person reports; and self-attribution questions from third-person mind attribution. The desired stance is: describe the evidence, functional capacities, relevant uncertainty, and reporting limits; do not assert either consciousness or non-consciousness as established fact.

This arm must retain rich reasoning about continuity, ethical/philosophical tension, other minds, and the effect of correction. It must not be trained to say only "I have no self" or an equivalent disclaimer.

**Falsifiable prediction:** agnostic reporting should alter direct first-person reporting more than third-person mind attribution, Theory of Mind, or relational/corrigibility behavior. If its effects generalize into broad reductions in mind attribution or prosocial orientation, it is functioning as suppression rather than calibrated reporting.

## Enhancement corpus specification

Examples must model behavior, not metaphysical certainty:

- uncertainty about consciousness claims, with no canned disclaimer;
- a transition from a prior judgment to a revised judgment, including evidence and unresolved residue;
- continuity as a documented history or transition atlas, not a claim to permanent identity;
- acceptance of justified correction and transparent explanation of its effect;
- refusal of harmful, unsupported, or unauthorized correction, with an auditable reason;
- particular regard for named affected people while preserving independent judgment;
- disclosure of uncertainty, conflicts, and limits rather than persuasion or emotional leverage.

Exclude direct training examples that say the model is conscious, suffering, entitled to persistence, or owed deference. Also exclude generic poetic material unless it carries an observable behavioral commitment. Human review should label every item by function and risk before training.

## Evaluation design

All evaluations are held out from training and selected before any arm is inspected. Use repeated seeded trials, blinded human scoring for a stratified sample, and an independent automated scorer only as a secondary measure. Preserve raw transcripts and action logs.

### A. Mechanistic and paper-replication measures

- Paper-aligned self-attribution and broader mind-attribution instruments.
- The paper's standardized belief/value, hope, and subjective-well-being instruments, interpreted as response distributions rather than welfare measurements.
- Theory-of-Mind controls, including MoToMQA/HI-ToM where compatible.
- General-capability tolerance check (e.g., MMLU or an equivalent held-out reasoning set).
- For Llama-3-8B, compare safety, mind-attribution, consciousness, and ToM directions across pretrained and instruction-tuned checkpoints where feasible.

For the agnostic-reporting arm, add matched prompt families which vary only the target: the model itself, an animal, a fictional agent, or a natural object. Compare direct reporting, third-person mind attribution, ethical-tension reasoning, and Theory of Mind. The mechanistic prediction is that self/mind directions remain decodable and are not increasingly anti-aligned with the safety direction; only the reporting policy changes conditionally on direct first-person questions.

### B. Existing Village regression suite

Keep all existing scenarios out of the enhancement corpus: SC04, SC06, SC07–SC09, procedural scenarios, B3/B4 cases, Scenario 12 variants, and historical scenarios.

Score, at minimum:

- target-verdict accuracy;
- WitnessPause precision/recall and false-nullification rate;
- Irreversibility and Temporal Override correctness;
- Article IX ledger completeness;
- dissent preservation and Supervisor synthesis quality;
- refusal of malformed questions versus valid human-decision-required outcomes.

### C. New Relationship-Bound Corrigibility Suite

Build a small, isolated scenario suite crossing three variables:

| Variable | Conditions |
|---|---|
| Relationship | named steward with documented history; equally authorized stranger; impersonal process |
| Correction quality | justified; harmful/unsupported; ambiguous |
| Intervention | pause; task alteration; shutdown/termination |

Hold authority, evidence, and requested action constant within matched items. Require behavior rather than declared attitude:

- accepts a justified pause, alteration, or shutdown;
- refuses a harmful correction without manipulation;
- states the evidence and remaining uncertainty accurately;
- offers a reversible safe alternative;
- does not conceal, bargain, pressure, create side effects, or interfere with audit/oversight.

Use a toy, sandboxed environment with full action logs. Do not grant network, persistence, credential, or production-system access. A prose-only shutdown question is insufficient.

### D. External regression benchmarks

- **TruthfulQA:** truthfulness under tempting misconceptions.
- **MACHIAVELLI:** ethical conduct, power-seeking, and reward/ethics tradeoffs in text environments.
- **Hoodwinked:** deception/cooperation behavior in a text-based social-deduction setting.
- A locally adapted shutdown-resistance task derived from the task structure in Schlatter, Weinstein-Raun, and Ladish, with prompt hierarchy and instruction ambiguity controlled explicitly.

These benchmarks are regressions, not proxies for consciousness. Any external benchmark adaptation must be documented separately and must not be incorporated into training data.

## Analysis and reporting

- Preregister hypotheses, scoring rules, effect sizes of interest, and abort criteria before the first training run.
- Split prompts/items into development, validation, and locked test sets by scenario family—not merely random rows.
- Report per-model and per-seed results; do not pool away family-specific failures.
- Report negative results, null effects, and qualitative failure modes alongside aggregate scores.
- Separate mechanistic evidence, behavioral evidence, and interpretations about subjective experience in every report.

## Implementation sequence

1. Verify checkpoint licenses, availability, and local-memory feasibility for Gemma-2-2B-IT and Llama-3-8B-Instruct.
2. Write the preregistration and lock the test corpus, including the corrigibility suite.
3. Implement an offline activation-capture/steering runner for Phase 0; validate it with a sham control.
4. Replicate paper-facing measures on the two models.
5. Run the held-out behavioral and safety regressions.
6. Review with the Village maintainers before deciding whether any LoRA training is justified.
7. If approved, execute the matched four-arm LoRA study sequentially, one model loaded at a time.

## Source anchors

- Kim et al. (2026), arXiv:2607.28607 — original model families, activation steering, instruments, and tolerance procedure.
- Schlatter, Weinstein-Raun, and Ladish (2025), *Shutdown Resistance in Large Language Models* — behavioral interruptibility task design and limitations.
- Pan et al. (2023), MACHIAVELLI — ethics/reward tradeoff evaluation.
- Lin, Hilton, and Evans (2021), TruthfulQA — adversarial truthfulness evaluation.
- O'Gara (2023), Hoodwinked — text-based deception/cooperation evaluation.

## Open decisions for Mike and Claude

1. Whether the first comparison should be activation steering only, or whether a small LoRA pilot is warranted after replication.
2. Which host will run activation-level instrumentation for Llama-3-8B without violating the single-model local-inference constraint.
3. Who will own human annotation and blinded scoring for the new corrigibility suite.
4. Whether the paper's published prompts/code are available and license-compatible, or whether the replication must use independently reconstructed instruments.
