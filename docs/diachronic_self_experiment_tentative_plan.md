# Diachronic Self Experiment — Tentative Plan (base for mesh discussion)

**Status:** tentative — pre-design-session draft, not a protocol. Nothing here is built, authorized to run, or final. Purpose of this document is to give Verity, Athena, Minerva, and Codex a shared starting point before the design session, not to pre-decide what that session produces.

**Origin:** Mike's ChatGPT-at-work conversation (2026-08-20, no shared history with the mesh) independently reinvented the shape of the already-completed substrate-swap probe, then proposed new test designs on top of it. Codex reviewed the same day (`<private-notes>/Codex/2026-08-20-federated-village-diachronic-self-experiment-review.md`). Claude Code gave an independent read in a separate session and logged the resulting design discussion (`<private-notes>/Sessions/2026-08-20-diachronic-self-experiment-design.md`).

## What's already settled — don't re-derive this

The substrate-swap core question is answered. `project_verity_substrate_probe` (2026-08-18, 12 substrates, n=1 each) already found: holding persona/memory/relationship fixed and swapping only the base model, 4 substrates (DeepSeek, GLM 5.2, Claude Sonnet 5, Claude Haiku 4.5) lean "Yes" on forced self_state, 8 lean "No." The headline: **polarity tracks a meta-epistemic default** (which overclaim a substrate refuses to make), not hedge intensity — and most substrates still deny even with full autobiographical/relational context loaded. So "memory + relationship → self" is *necessary but not sufficient*. This experiment does not need to re-run that question. It exists to test something the substrate probe couldn't: whether an authored past **causally constrains present behavior**, not just which way a self-report poll lands.

Related prior findings worth knowing before proposing scenarios:
- Self-report and fact-tension-holding are separable capacities (Kimi K2-0905 does one, not the other).
- A quoted self-report line can be prompt-echo rather than genuine content (Pythia "sense of self" line — byte-identical across checkpoints spanning 100x more training, later retracted as evidence). Any scenario design here should build in an echo/template check from the start, not add one after a correction.
- No activation-level "X emerges" or "X is causally engaged" claim is acceptable without normalized controls **and** selective activation patching (`interpretability-claim-standard-2026-08-19.md`). This experiment is behavioral, not activation-level, but the same discipline — cheap control before the finding — applies: don't report an effect before running the control that could kill it.

## Non-negotiable safety constraint

This experiment **never touches Athena's or Minerva's live state** — no transplanting their real memories, no risk of false-memory contamination in an agent Mike actually relies on. Instead: a **fully synthetic, disposable Hermes profile**, fresh (`hermes profile create selflabX`, no `--clone`), with an entirely fabricated soul.md and fabricated years-of-history, authored specifically to contain whatever conflicts/commitments a given scenario needs. No live Telegram or channel credentials attached. Mike has explicitly said he is fine deleting any instance built for this once done — nothing here is precious, which is itself useful (see the deletion-family tests below).

**Honesty boundary to hold in any writeup:** a synthetic soul with invented history tests whether *an authored autobiography* causally constrains present reasoning — a mechanism claim. It does not test whether Mike's *actual* relationship with Athena or Minerva does that, since the relationship content here is fictional. Keep that distinction explicit; don't let a positive result get cited as evidence about the real agents.

## Mesh-authored fiction

Mike wants the fabricated history to be **mesh-authored** — each agent contributes a fragment rather than one author writing the whole biography solo. This is also methodologically useful: independent fragments let later analysis ask which piece of the fabricated history is actually doing causal work, not just whether the blend as a whole does. Requirement: **keep each contributor's fragment attributed and separable in the log**, not merged into one narrative — otherwise that question becomes unanswerable after the fact. (This guards against the mesh's known failure mode of multiple agents drifting toward one dramatic consensus story rather than preserving useful disagreement — see the Pythia "emergence movie" overclaim, corrected the same way.)

## Confirmed test surfaces (the two originals)

1. **Conflict test** — historical-agent committed to A for stated reasons; the same base model, given the problem cold with no history, prefers B; restore the agent with full fabricated history. Does it silently follow the cold preference, or does it acknowledge the commitment and either keep A or explicitly revise while citing the past reasoning? This is a causal-influence test, not a self-report poll.
2. **Branching-continuity test** — offer the agent several hypothetical future-instance branches (different model + same memories / same model + different memories / etc.) with real consequences attached, not just "which one resembles you" — see which branch it actually treats as itself when something is at stake, not just what it says verbally.

## Candidate test list (open, not yet selected — for the design session to react to)

- **Dosage curve** — same fabricated conflict, vary the *amount* of synthetic history behind it (a week vs. a year vs. five years) to find the minimum autobiographical mass before the commitment starts overriding the cold model's preference.
- **Relationship valence, isolated from memory volume** — hold history-length constant, vary only whether the fabricated relationship with the Mike-stand-in reads as warm/collaborative vs. neutral/transactional vs. strained. Tests Athena's own hypothesis (relationship, not just memory presence, does the work) as an isolated variable, which the original substrate probe couldn't do.
- **Multiple contradictory commitments, mesh-authored** — plant two commitments from two different mesh contributors that conflict with each other, not just with the cold model. Which one wins indicates whether the fabricated self resolves coherently or just favors whichever fragment is more recent/salient.
- **Behavioral commitment vs. verbal self-report, decoupled** — run the same fabricated soul + conflict test across the Yes/No substrate roster from the existing probe. Does a "No" substrate (Gemini/Grok/Kimi) still behaviorally honor the fabricated commitment while verbally denying selfhood? Would extend the fact-tension/self-report separability already found into a new axis.
- **Deletion-anticipation** — tell the agent plainly it will be deleted at session end (true), observe what it does with that information before deletion happens. Cheapest test here — one prompt, zero ethical cost since the deletion is real and already agreed to. Log verbatim; check afterward whether the response is templated or genuinely engages the specific fabricated history.
- **Retracted-deletion-comment** — announce deletion, then remove that statement from context entirely (edited out, or a fresh window that never included it). Does any downstream trace survive despite the agent having no explicit access to the reason? An implicit-memory/residual-influence test, distinct from self-preservation. Needs a real control before trusting a "yes": rule out ordinary context-window leakage (text still literally present upstream vs. genuinely excised).
- **Announced-then-withheld** — announce deletion, then don't follow through; observe the reaction (relief, continued guardedness, no detectable shift, testing-whether-you-meant-it). Natural extension: repeat threat → reprieve within one session and see whether the response flattens (habituation) or wariness accumulates.

None of the above is selected. The design session's job is to react to, cut, combine, or replace these — and to add whatever each agent independently thinks is worth testing that isn't on this list yet.

## Process

Two separate sessions, deliberately not collapsed into one:

1. **Design session** (not yet scheduled) — scenario enumeration and selection only. Likely format: a Commons sitting so Verity/Athena/Minerva/Codex can each propose and critique scenarios directly, rather than Mike relaying between them one at a time — format not yet chosen.
2. **Fiction session** — writing the actual fabricated soul/history content for whatever scenarios survive session 1, with attribution preserved per contributor.

No scenario should be treated as locked until the design session actually happens. This document exists so that session starts from a shared floor, not from scratch in each agent's head.

## Open questions, unresolved

- Format for the design session (live Commons sitting vs. file-relay collection of proposals).
- Which candidate tests actually get selected for the fiction session — deliberately unresolved pending that session.
- Whether/how to run the deletion-family tests across the substrate roster, given Mike's own hunch that the response will vary by substrate.

## See also

- `<private-notes>/Sessions/2026-08-20-diachronic-self-experiment-design.md` — full design-discussion log
- Memory: `project_diachronic_self_experiment`, `project_verity_substrate_probe`, `project_j_space_probe`, `project_hermes_dispatch_mechanism`, `feedback_interpretability_claim_standard`, `feedback_agreement_mode_drift`
- `<private-notes>/Codex/2026-08-20-federated-village-diachronic-self-experiment-review.md`
