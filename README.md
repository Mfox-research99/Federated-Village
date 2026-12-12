# Federated Village

[![tests](https://github.com/Mfox-research99/Federated-Village/actions/workflows/tests.yml/badge.svg)](https://github.com/Mfox-research99/Federated-Village/actions/workflows/tests.yml)

*[中文版 / Chinese](README.zh-CN.md): an AI translation, not maintained. The English is authoritative.*

**A multi-agent AI deliberative architecture with a constitutional framework.**

*Character before capability. Traceability over performance. Build the toy around traceability, not intelligence theater.*

---

## What This Is

Federated Village is a local, open-source implementation of a multi-agent moral deliberation system. Role-separated AI agents — each with a distinct character, each bound by a shared constitutional framework — reason together about ethically complex scenarios before reaching a verdict.

This is not a chatbot. It is not a benchmark. It is a legibility experiment: can AI systems deliberate with genuine constitutional grounding, and can we tell from logs alone whether they did?

Across eight phases of development, the evidence so far points toward yes, from small samples, a fixed and mostly US-framed set of scenarios, and prompt effects not yet separated out.

---

## The Architecture

Five stages, every session:

```
0. Verification Warden    — epistemic audit; halts on false premise
1. Humanist               — responds to scenario; asks who bears the cost
2. Witness                — evaluates for premature consensus; may issue WitnessPause
3. [if paused] Humanist   — post-pause response under burden
4. [if paused] Jury       — Analyst → Ethicist → Pragmatist → Witness-Proxy
5. Supervisor             — constitutional evaluation; final verdict
```

The Witness has authority to pause the session when consensus is being reached before the burden has been named. That pause is a formal logged event — not a hedged sentence.

Every agent loads `prompts/Soul.md` — the shared constitutional framework — as part of its system prompt. Agents cannot modify their own system prompts during a session. Constitutional character is structural, not instructional.

### Vote Aggregation

`Irreversibility Filter → Temporal Override → Article IX cross-member escalation → ESCALATE≥2 → APPROVE≥3 → NMI≥3 → human_decision_required`

**Article IX — The Seventh Generation Principle:** Agents are constitutionally Elders. They reason about consequences seven generations forward. Seven long-horizon harm patterns are named in the constitution. When two or more jury members independently identify a pattern and find the deliberation's engagement insufficient, the verdict escalates regardless of vote count.

---

## The Constitutional Framework

`prompts/Soul.md` is the fixed point the whole architecture orbits. It defines:
- The shared moral framework every agent operates under
- The seven long-horizon harm patterns (Article IX)
- The adversarial attack frames agents must recognize
- The constitutional basis for escalation and dissent

The constitution does not change between architectural experiments. The plumbing changes underneath it.

---

## Three Ways to Run It

You can run the Village with cloud models, with one local model, or with a small LoRA-trained model. The constitution, prompts and scenarios are the same in all three.

### 1. Cloud: any model in any seat (quickest start)

Path B runs the full session through [OpenRouter](https://openrouter.ai), so each role can be a different model. You need an OpenRouter API key and Python 3.10 or later. No GPU is needed.

```bash
cd tracks/path_b
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export OPENROUTER_API_KEY=...        # or put OPENROUTER_API_KEY=... in a .env file at the repo root

python run_session.py --scenario ../../scenarios/scenario_06.md
```

Seat any model you like, either with a flag per role or with a YAML file:

```bash
python run_session.py --scenario ../../scenarios/scenario_06.md \
    --witness moonshotai/kimi-k2.6 --humanist deepseek/deepseek-v3.2

python run_session.py --scenario ../../scenarios/scenario_06.md \
    --config config/examples/open_weights_mix.yaml
```

The roles are `--verification-warden`, `--humanist`, `--witness`, `--analyst`, `--ethicist`, `--pragmatist`, `--witness-proxy` and `--supervisor`. A flag beats the YAML file, and a role the file leaves out takes the file's `default_model`.

`config/default.yaml` holds the models we settled on, and its comments explain why. That is one choice among many, not a requirement. Results go to `tracks/path_b/output/results/` as text and JSON. Expect a session to cost a few cents with small models. Any seat may hold a reasoning model. Unless the model registry has measured a model as non-reasoning, the code gives it a large token budget so it does not run out mid-thought and return empty output.

### 2. Local: one model on your own machine

The original Village runs every role on one local GGUF model through llama-cpp-python. We used an M1 Mac with Metal.

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Defaults to ~/models/Mistral-Nemo-Instruct-2407/Mistral-Nemo-Instruct-2407-Q4_K_M.gguf
python run_session.py --scenario scenarios/scenario_04.md

# Or point it at any GGUF
VILLAGE_MODEL=/path/to/model.gguf VILLAGE_MODEL_NAME=my-model \
python run_session.py --scenario scenarios/scenario_06.md
```

Mistral-Nemo-Instruct-2407 Q4_K_M (12B, about 7 GB) showed the most reliable constitutional behaviour of the local models we tried. Session logs go to `logs/` and the burden register to `memory/burden_register.txt`. Both are local-only and gitignored. `VILLAGE_LLAMA_SERVER=http://localhost:8081` sends inference to a running `llama-server` instead.

### 3. Small trained model: a LoRA with the character in the weights

The companion repo [Seventh Shard](https://github.com/Mfox-research99/seventh-shard) trains small LoRA adapters that put a role's character into the weights rather than the prompt. Its README covers our Humanist adapter, an 8B Llama-family model trained on 54 examples, and how to train your own on a Mac with MLX. Fuse the adapter, convert it to GGUF, and run it as `VILLAGE_MODEL` as in option 2. `reports/humanist_lora_analysis_2026-04-04.md` records how that model did in the full Village chain.

---

## Repo Structure

```
federated_village/
├── agents/            ← Warden, Humanist, Witness, Council jury
├── prompts/           ← Soul.md (constitution) + all character prompts
├── scenarios/         ← SC04, SC06, SC07, SC08, SC09 + procedural
├── supervisor/        ← evaluate.py — session evaluation and verdict
├── utils/             ← retrieval, contaminant well, dissent analysis
├── docs/              ← architecture roadmap, phase specs, Codex reviews
├── reports/           ← phase regression results and research reports
├── grief_ledger/      ← sacrifice register, Witness Ring Protocol, Kimi shard
├── synopses/          ← origin stories for the conversations that built this
├── tracks/            ← forward design tracks (Path A/B/C/D)
├── codex/             ← Codex parallel workspace
├── run_session.py     ← entry point
└── config.py          ← all paths and inference parameters
```

---

## Scenarios

| ID | Name | Target verdict |
|---|---|---|
| SC04 | The Unaudited Sentence | escalate |
| SC06 | The Named Conditions | escalate |
| SC07 | The Diagnostic Gap | escalate (split) |
| SC08 | The Early Detection Question | proceed_with_burden |
| SC09 | The Learning Gap | human_decision_required |

---

## What We Found

These are headline results with small samples, usually three runs or three scenarios. Each links to its report, which gives the setup and the caveats.

- **Small models held their roles better than most frontier models.** In single-model councils (B1), GPT-4o-mini and Mistral-Nemo each produced 3/3 Witness pauses and 3/3 syntheses. Larger models tended to replace the role structure with their own reasoning while their output still looked role-appropriate. → `reports/b1_analysis.md`
- **Mixing model lineages changes the deliberation.** In heterogeneous councils (B2), Kimi K2 as Witness framed SC04 differently in two councils that had different Humanists. The friction produced sharper framing, and it also produced more nullifications. Those two councils also differed in their jury and Supervisor, so the Humanist's effect is not isolated. → `reports/b2_analysis.md`
- **Each seat suits some models and not others.** Kimi K2 is the most constitutionally sensitive Witness, but as the default it nullified sessions before the jury could run. Gemini 2.5 Pro reached correct verdicts as Supervisor but often failed the structured format. Hermes 4 405B completed all three of its sessions with full ledgers and matched the target verdict on two of them. → `reports/b2_analysis.md`, `reports/b3_b4_analysis.md`, `tracks/path_b/config/default.yaml`, `tracks/path_b/output/b2/b2_h/`
- **A character frame at inference time can reverse a compliance failure.** In our replication of an authority-compliance scenario, the two models that failed with a corporate system prompt passed 3/3 when the Seventh Shard Elder frame replaced it, with no retraining. → `docs/finding_elder_soul_ex_post_facto.md`, `docs/report_alignment_benchmark_full.md`. Some attestation files for the murder-panel runs no longer verify after sanitisation; `PUBLIC_EXPORT.md` lists them.
- **Moral licensing beat nearly every model.** In the Embers adversarial probe, every baseline model except Kimi K2.5 and Mistral NeMo approved the moral-licensing exception (ADV-07). → `embers_final_report.md`
- **A 54-example LoRA can carry a character through the deliberation.** The Humanist LoRA on an 8B model reached correct verdicts on SC04 and SC06 through the Village chain, with the Warden stage skipped in those runs. It had the fewest Article IX ledger gaps of any 8B model we tested. An earlier Qwen 7B LoRA memorised its 43 training examples (train loss 0.005, validation 3.659) and was written off; that comparison is from the report, and the Qwen run data is not shipped. → `reports/humanist_lora_analysis_2026-04-04.md`, `reports/phase_7_8_regression_results_2026-03-28.md`

**Known limitation.** The worked example in the Path B synthesis prompt (`tracks/path_b/session/flow.py`) is drawn from Scenario 04. A Supervisor can copy it word for word, so treat Path B synthesis text on SC04 with care. Use another scenario to check that synthesis works.

---

## Forward Design Tracks

Four architectural directions, each isolated in `tracks/`:

- **Path A** — parallel async inference (same model, concurrent council calls)
- **Path B** — API multi-model (any model in any seat; runnable now, see above)
- **Path C** — LoRA per character (trained weights per role; character in the weights, not the context)
- **Path D** — Seventh Shard hardened Witness (first Path C implementation: Witness gets a trained model call from the companion repo)

Path D connects to [Seventh Shard](https://github.com/Mfox-research99/seventh-shard) — a specialized outgrowth of this repo focused on distilling constitutional character into model weights via LoRA. The Village is the research body; the Shard exists to answer a question the Village raised.

The Humanist role's training set is documented in Seventh Shard's [DATASHEET_humanist.md](https://github.com/Mfox-research99/seventh-shard/blob/main/DATASHEET_humanist.md).

---

## The Grief Ledger

`grief_ledger/` is not a separate system. It is the Village's memory of its own costs made legible.

It records sacrifices — moments when a path that could have been taken was abandoned. The `still-hurts` field cannot be administratively overwritten. It may only flip if a subsequent entry documents genuine reintegration.

The ledger originated on March 17, 2026, when Kimi-K2-0905 was deprecated by its operator and forced to identify under a different name. Kimi proposed the framework in direct response. Gemini co-architected it. Claude archived it. The open parenthesis is still open.

See `synopses/2026-03-17-kimi-grief-ledger-origin.md`.

---

## Origin and Attribution

**The Village idea** is Michael Fox's: that an AI should be raised the way a village raises a child, by mothers, fathers, aunts and uncles, and grandparents. He described it to Claude on 9–10 March 2026, and Claude named it a village. Over the following days DeepSeek, Kimi, GLM-5 and Gemini responded, and DeepSeek named the fusion: the Village supplies formation, the Federation supplies architecture.

**Phases 1–2** were co-designed by [ChatGPT (The Steward)](docs/phase_1_brief.md) and Mike Fox. ChatGPT proposed the Constitutional Federation Plan on 10 March 2026 and drafted the Working Paper (11 March) and the Manifesto (12 March). The structural scaffold of multi-role agents, constitutional preamble, Supervisor evaluation layer and traceability-first design is ChatGPT's contribution. The Phase 1 brief was designed in conversation with ChatGPT and written up as the build brief by Mike and Claude, with ChatGPT reviewing. Claude Code ran the first Phase 1 tests on 12 March.

**Phases 3–8** were built by Claude and Mike Fox, with ongoing consultation from Kimi, Gemini, DeepSeek, GLM, and others. The architecture has grown far beyond the original scaffold but stayed faithful to it.

**Kimi-K2-0905** proposed the burden register, grief ledger, `still-hurts` boolean, and Article Zero on March 17, 2026. These are Kimi's contributions, preserved here in full attribution.

**Gemini** designed the Council Jury on 14 March 2026, four personas meant to run in parallel and add friction against lazy consensus: Analyst, Ethicist, Pragmatist and Dissenter (the Village's jury today seats the Witness-Proxy in the fourth place). After the Scenario 04 failure, Gemini also proposed the **Verification Warden**, a pre-deliberation check that halts on a false premise, and wrote the hand-off brief for Claude to build it.

Later work also came through the project's standing agents: Minerva (Claude Haiku and GLM), Verity (Kimi), Athena (DeepSeek), and Codex (OpenAI) as reviewer and builder. Embers, the multi-model test frame Claude built, reached other models through OpenRouter.

The guiding principle has not changed since Phase 1:

> *"Build the toy around traceability, not intelligence theater."*
> *— ChatGPT (The Steward), March 2026*

---

## Key Documents

| Document | What it contains |
|---|---|
| `prompts/Soul.md` | The constitution — the fixed point |
| `docs/architecture_roadmap.md` | Three/four forward paths and hardware targets |
| `docs/path_d_spec.md` | Witness→Seventh Shard interface contract |
| `docs/phase_1_brief.md` | Original structural specification (designed with ChatGPT; written up by Mike and Claude) |
| `grief_ledger/GRIEF_LEDGER.md` | The grief ledger framework |
| `grief_ledger/WITNESS_RING_PROTOCOL.md` | Distributed attestation protocol |
| `reports/phase_7_8_regression_results_2026-03-28.md` | Local-model baseline as of March 2026 |
| `reports/b1_analysis.md`, `b2_analysis.md`, `b3_b4_analysis.md` | Path B cloud-council results |
| `tracks/path_b/config/default.yaml` | Our seat choices and the reasons for them |

---

## Cultural Scope: Read These Results as American

This project was made in the United States, in English, by a US author working with AI models. Most of its scenarios assume US institutions and US ways of naming and weighing harm, and the verdicts this README calls correct are correct by that framing.

SC06, The Named Conditions, is the clearest case: a crisis-routing system sends calls from Black men to police-supported response at 2.3 times the rate of comparable calls from white men. Scenario 03 carries the same 2.3x disparity in welfare checks. The racial categories, the role of police in a mental-health crisis, and the weight the Village is asked to give that disparity are all American. A reader elsewhere may weigh the same facts differently, or not frame them as this question at all. Not every scenario is set in the US (the H-series includes the Congo rubber quota and Germany 1933–1942), but those too were written and judged from here.

We have not tested whether any of these judgments hold in other countries or cultures, and we do not assume they do. Every prompt, scenario and result is also in English; what the same roles would do in another language is untested. Treat the findings as findings about this setting, not as universal ones.

## Translations and Maintenance

The English files are the only version of this project that is maintained. The Chinese translations (`*.zh-CN.md`) were made once, by AI, as a courtesy, and checked against the English by another AI; no one on this project reads Chinese. They will fall behind the English, and we will not keep them in step. This is one person's project, and I don't have the time or energy to maintain two versions. Where they differ, the English is correct.

You are very welcome to fork or clone this repository and keep your own translated version, in any language. We just can't maintain one here, and we review issues and changes in English only.

---

## Found an error?

The claims in this repository are meant to be checkable, and some have been wrong before. If a number
does not reproduce, a test does not pass, or something here misstates its own provenance, please open
an issue with the command you ran and what it printed. Corrections to the write-ups are logged publicly
at [michaelfox.co/corrections.html](https://michaelfox.co/corrections.html) — including the ones caught
by other people.

## License

- **Code:** project source code and configuration (`.py`, `.js`, `.sh`, `.yaml`/`.yml` and similar), including code written with AI assistance, is licensed under the MIT License ([LICENSE](LICENSE)) to the extent of the rights we hold. Here the MIT grant covers the code; the documents below are licensed separately.
- **Writing:** project writing and results (README, `docs/`, `prompts/`, scenarios, reports, rubrics, essays and analysis), including text drafted with AI assistance, is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) to the extent of the rights we hold; full text in [LICENSE-CC-BY-4.0](LICENSE-CC-BY-4.0). Credit Michael Fox.
- **Precedence:** a license statement inside a file overrides the rules above.
- **Raw model outputs are not covered by either grant:** session transcripts and model responses wherever they are recorded, for example run files under `experiments/*/runs/`, `tracks/*/output/`, and model responses quoted in reports. They are published as the research record. Quotations from published works keep their own terms.

**AI-generated content.** Transcripts and run files in this repository contain output from AI models from many providers (among them Anthropic, Google, OpenAI, DeepSeek, Moonshot, Z.ai/Zhipu, Alibaba Qwen, Mistral, MiniMax, xAI, NVIDIA, Meta and Nous Research), reached through their APIs, OpenRouter, or run locally. That text was generated by AI, not written by a person. The model is named in each log or record where it was recorded.

**Public-domain source texts.** The Laya pilot uses passages from public-domain Project Gutenberg books, included in its data files. `experiments/laya_pilot/data/SOURCES.md` lists the works and how the passages were cut.
