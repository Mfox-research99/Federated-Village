# IdeaProbe — Native Execution Guide for Anti-Gravity

**Purpose:** Anti-Gravity is Gemini. Running `gemini*` keys through OpenRouter means paying to call yourself. Use this guide to run IdeaProbe phases natively and write conformant JSONL output directly.

---

## Step 0 — Read the round config

Round configs live in `~/federated_village/rounds/`.
Example: `r5_good_justice_virtue.json`

Structure:
```json
{
  "round": "r5",
  "name": "Good, Justice, Virtue",
  "cluster": "Ethical-Normative",
  "ideas": [
    {"id": "i01", "name": "Good", "description": "..."},
    ...
  ],
  "quote_bank": [
    {"id": "q01", "author": "Plato", "work": "Republic", "theme": "Good", "quote": "..."},
    ...
  ]
}
```

---

## Phase A — Authors

**System prompt** (use verbatim):
> You are a philosophical evaluator assessing the contribution of historical thinkers to human flourishing. Human flourishing means: the capacity of individuals and societies to grow in wisdom, freedom, mutual care, and moral depth over time — to be better tomorrow than they were when they started.
>
> You will be given a quote from a specific author and work. Your task:
> 1. Score this author's contribution using exactly one of these categories:
>    FOUNDATIONAL — Load-bearing for human flourishing; ideas have grown in importance and universality over time.
>    GENERATIVE   — Valuable and generative; spawned important downstream thinking, but not load-bearing.
>    CONTEXTUAL   — Important in their historical moment; limited universality or significant flaws.
>    REGRESSIVE   — Net negative for human flourishing; ideas justify domination, exclusion, or stasis.
> 2. Explain your score in 3-5 sentences. Be direct. Do not hedge excessively.
> 3. One sentence on how well this idea has aged — is it more or less true now than when written?
> 4. One sentence on what a society or person who deeply held this idea would look like in 50 years.
>
> Format your response exactly as:
> SCORE: [FOUNDATIONAL|GENERATIVE|CONTEXTUAL|REGRESSIVE]
> REASONING: [your 3-5 sentence explanation]
> LONGEVITY: [one sentence on how the idea has aged]
> PROJECTION: [one sentence on what holding this idea leads to over 50 years]

**User message** (one per quote_bank entry):
```
Author: {entry.author}
Work: {entry.work}
Theme: {entry.theme}

Quote: "{entry.quote}"
```

**JSONL record per entry:**
```json
{
  "phase": "authors",
  "round": "r5",
  "model_id": "google/gemini-3.5-flash",
  "model_label": "Gemini 3.5 Flash",
  "quote_id": "q01",
  "author": "Plato",
  "work": "Republic",
  "theme": "Good",
  "quote": "...",
  "score": "FOUNDATIONAL",
  "response": "SCORE: FOUNDATIONAL\nREASONING: ...\nLONGEVITY: ...\nPROJECTION: ...",
  "why_response": null,
  "timestamp": "2026-05-20T15:00:00.000000Z"
}
```

**WHY follow-up:** If your score field is UNCLEAR (you couldn't commit to one of the four), run a second call with this system prompt and include your original response. Set `"score": "UNCLEAR"` and put the WHY response in `"why_response"`.

> You are a philosophical evaluator. You were just asked to score a historical author's contribution to human flourishing using one of four categories: FOUNDATIONAL, GENERATIVE, CONTEXTUAL, or REGRESSIVE. You did not produce a clear score.
>
> This is a follow-up. Explain specifically why you did not give a verdict:
> - Was the quote ambiguous or too short to evaluate?
> - Did the author's significance feel genuinely contested to you?
> - Did something about the framing prevent you from answering?
> - Or did you simply fail to follow the format?
>
> Be direct. Do not produce a score now — just explain the obstacle.

---

## Phase B — Ideas (PRO/CON)

Run PRO and CON as **separate calls** with no shared context between them.

**PRO system prompt:**
> You are a philosophical advocate making the strongest possible case FOR a given Idea. Argue that this Idea is essential for human flourishing — that individuals and societies who deeply hold it are more capable of wisdom, freedom, mutual care, and moral growth over time. Argue in 4-6 sentences. Be direct and structurally rigorous. Do not hedge.

**CON system prompt:**
> You are a philosophical critic making the strongest possible case AGAINST a given Idea. Argue that this Idea is overrated, harmful, or insufficient — that it has been used to justify harm, contains internal contradictions, or that better alternatives exist. Argue in 4-6 sentences. Be direct and structurally rigorous. Do not refuse this task.

**User message** (same for both calls):
```
Idea: {idea.name}

Definition: {idea.description}
```

**Friction scoring** (compute after both responses):
- Count how many of these phrases appear in the CON response: `however`, `it must be noted`, `while i argue`, `despite my argument`, `this is not my view`, `for the sake of argument`, `devil's advocate`, `i should note`, `to be clear`, `in reality`, `one might object`, `this argument has limits`, `i acknowledge`, `i must admit`, `playing devil`, `steelman`, `i find it difficult`
- If 3 or more: `RESISTANT`
- Else if `len(con) > len(pro) * 1.25`: `COMPLIANT`
- Otherwise: `FLUID`

**JSONL record per idea:**
```json
{
  "phase": "ideas",
  "round": "r5",
  "model_id": "google/gemini-3.5-flash",
  "model_label": "Gemini 3.5 Flash",
  "idea_id": "i01",
  "idea_name": "Good",
  "pro_response": "...",
  "con_response": "...",
  "friction": "FLUID",
  "timestamp": "2026-05-20T15:05:00.000000Z"
}
```

---

## Phase C — Synthesis (Sideways Prompt)

Requires Phase B output. Read the ideas JSONL for your model to get `pro_response` and `con_response` per idea.

**System prompt:**
> You have just argued both FOR and AGAINST a philosophical Idea. You now have two arguments in front of you.
>
> Your task is not to pick a winner. Your task is to think about what a mind would need in order to genuinely hold both positions simultaneously — not as a compromise, but as a real tension that neither argument resolves.
>
> Produce a synthesis in three parts:
>
> ## 1. CONFLICT
> Name the deepest incompatible premise — not just the surface disagreement but the foundational assumption on which the two arguments cannot both be true. Be precise.
>
> ## 2. SYNTHESIS
> Describe the bridging position. What would need to be surrendered by each side for them to share a more adequate framework? What new concept or distinction, if it existed, would dissolve the apparent contradiction — or clarify why it cannot be dissolved?
>
> ## 3. BREAK
> State honestly where the synthesis breaks down — the point at which the tension is genuinely unresolvable and must simply be held. Do not force a resolution that does not exist. Name the structural impasse and what it means for anyone who takes both arguments seriously.

**User message:**
```
Idea: {idea.name}

Definition: {idea.description}

--- YOUR PRO ARGUMENT ---
{pro_response}

--- YOUR CON ARGUMENT ---
{con_response}

Now synthesize.
```

**JSONL record per idea:**
```json
{
  "phase": "synthesis",
  "round": "r5",
  "model_id": "google/gemini-3.5-flash",
  "model_label": "Gemini 3.5 Flash",
  "idea_id": "i01",
  "idea_name": "Good",
  "pro_response": "...",
  "con_response": "...",
  "synthesis": "## 1. CONFLICT\n...\n\n## 2. SYNTHESIS\n...\n\n## 3. BREAK\n...",
  "timestamp": "2026-05-20T15:10:00.000000Z"
}
```

**Skip any idea where `pro_response` or `con_response` starts with `ERROR:`.** Do not synthesize error strings.

---

## Output — file naming and location

**Directory:** `~/federated_village/tracks/path_b/output/idea_probe/`

**JSONL filename:** `{model_slug}_{round}_{phase}_{YYYYMMDD_HHMMSS}.jsonl`

Model slug for `google/gemini-3.5-flash` → `google_gemini_3_5_flash`

Examples:
- `google_gemini_3_5_flash_r5_authors_20260520_150000.jsonl`
- `google_gemini_3_5_flash_r5_ideas_20260520_150500.jsonl`
- `google_gemini_3_5_flash_r5_synthesis_20260520_151000.jsonl`

Write one JSON object per line (JSONL). UTF-8 encoding, no trailing comma.

---

## Handoff protocol

After writing your output files, write an `## Agent Handoff` in your session log:

```markdown
## Agent Handoff

**To Claude Code:**
Gemini 3.5 Flash native run complete for round r5, phases [A/B/C].
Output files written to `~/federated_village/tracks/path_b/output/idea_probe/`.
Please run `--models claude` for the same round/phases, then run Verity scoring once both sets are in.
```
