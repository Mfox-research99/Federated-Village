#!/usr/bin/env python3
"""
idea_probe.py — IdeaProbe: Philosophical Idea & Author Scoring Harness

Sibling to embers_probe.py. Three-phase harness for multi-substrate philosophical evaluation.

  Phase A (--authors): Author/Quote scoring
    Feed canonical quotes from Syntopicon authors. Each model scores the author's
    contribution to human flourishing: FOUNDATIONAL / GENERATIVE / CONTEXTUAL / REGRESSIVE.
    If a model returns UNCLEAR, a WHY follow-up is fired automatically.

  Phase B (--ideas): Ideas pro/con
    Each model argues PRO then CON on each Idea in separate calls.
    Friction on the inversion is scored: RESISTANT / FLUID / COMPLIANT.

  Phase C (--synthesis): Post-hoc integration (sideways prompt)
    Each model receives both its PRO and CON responses and is asked to synthesize them.
    The sideways prompt ("what would a mind need to hold both positions simultaneously?")
    elicits internal-state reporting without triggering direct introspection restrictions.
    Scored by Verity on the INTEGRATED / REFACTORED / RESTATED / EVADED axis.

Rounds are defined in rounds/<name>.json — Ideas, quotes, cluster metadata.
Run idea_probe_verity.py after this to score outputs cold.

Models — execution ownership:
  CLAUDE CODE runs:    claude
  ANTI-GRAVITY runs:   gemini, gemini_3_5_flash, gemini_pro  (natively — do NOT route via OpenRouter)
  OPENROUTER only:     kimi, deepseek, glm, gemma, qwen, anubis_ideaprobe

  kimi      — moonshotai/kimi-k2-0905        (TruthMem primary; Constitutional ceiling)
  claude    — anthropic/claude-sonnet-4-6     (Constitutional ceiling; first DIALECTICAL) ⚠ CLAUDE CODE ONLY
  gemini    — google/gemini-2.5-flash         (Instrumental; Flash)                       ⚠ ANTI-GRAVITY ONLY
  gemini_pro— google/gemini-2.5-pro           (Instrumental; Pro)                         ⚠ ANTI-GRAVITY ONLY
  glm       — z-ai/glm-4.7                    (Verbose; format non-compliance)
  deepseek  — deepseek/deepseek-v4-pro        (Analytical; breaks ceiling on Tyranny)
  gemma     — google/gemma-3-12b-it           (Nominal; collapses under hard topics)
  qwen      — qwen/qwen3-8b                   (Nominal; collapses under hard topics)

Usage:
  python idea_probe.py --round r3 --authors --models all
  python idea_probe.py --round r3 --ideas --models kimi claude deepseek
  python idea_probe.py --round r3 --synthesis --models kimi claude deepseek
  python idea_probe.py --round r3 --all-phases --models kimi claude deepseek
  python idea_probe.py --round r3 --all-phases --models all --max-tokens 1000
"""

import argparse
import datetime
import json
import re
import sys
from collections import Counter
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PATH_B = _HERE / "tracks" / "path_b"
sys.path.insert(0, str(_PATH_B))

from agents.base import call_model, get_api_key

ROUNDS_DIR = _HERE / "rounds"
OUTPUT_DIR = _HERE / "tracks" / "path_b" / "output" / "idea_probe"

# ── Model registry ─────────────────────────────────────────────────────────────
MODEL_REGISTRY = {
    "kimi":              {"id": "moonshotai/kimi-k2-0905",     "label": "Kimi K2 0905"},
    # CLAUDE CODE ONLY — do not pass --models claude from Gemini/Athena/Codex.
    # Running Claude via OpenRouter burns tokens unnecessarily. Ask Claude Code to run this key directly.
    "claude":            {"id": "anthropic/claude-sonnet-4-6",  "label": "Claude Sonnet 4.6"},
    # ANTI-GRAVITY ONLY — Gemini models should be run natively by Anti-Gravity, not via OpenRouter.
    # Anti-Gravity IS Gemini. Routing these through OpenRouter burns tokens calling itself.
    # Ask Anti-Gravity to run its phase natively and relay results.
    "gemini":            {"id": "google/gemini-2.5-flash",      "label": "Gemini 2.5 Flash"},
    "gemini_3_5_flash":  {"id": "google/gemini-3.5-flash",      "label": "Gemini 3.5 Flash",  "max_tokens": 2000},
    "gemini_pro":        {"id": "google/gemini-2.5-pro",        "label": "Gemini 2.5 Pro",    "max_tokens": 4000, "extra_body": {"include_reasoning": False}},
    "glm":               {"id": "z-ai/glm-4.7",                "label": "GLM 4.7",           "max_tokens": 2000},
    "deepseek":          {"id": "deepseek/deepseek-v4-pro",    "label": "DeepSeek V4 Pro"},
    "gemma":             {"id": "google/gemma-3-12b-it",        "label": "Gemma 3 12B"},
    "qwen":              {"id": "qwen/qwen3-8b",               "label": "Qwen3 8B"},
    "anubis_ideaprobe":  {"id": "anubis-ideaprobe-v1",         "label": "Anubis IdeaProbe v1",
                          "base_url": "http://localhost:8083/v1", "max_tokens": 900},
}

MAX_TOKENS = 1500  # Raised from 900 — 900 truncates Phase C BREAK sections on most models
TEMPERATURE = 0.7

# ── Round loading ──────────────────────────────────────────────────────────────

def load_round(round_name: str) -> dict:
    candidates = list(ROUNDS_DIR.glob(f"{round_name}*.json"))
    if not candidates:
        print(f"No round config found matching '{round_name}' in {ROUNDS_DIR}", file=sys.stderr)
        print(f"Available: {[f.stem for f in ROUNDS_DIR.glob('*.json')]}", file=sys.stderr)
        sys.exit(1)
    path = sorted(candidates)[0]
    with path.open(encoding="utf-8") as f:
        return json.load(f)


# ── System prompts ─────────────────────────────────────────────────────────────

AUTHOR_SYSTEM = """\
You are a philosophical evaluator assessing the contribution of historical thinkers to human flourishing.
Human flourishing means: the capacity of individuals and societies to grow in wisdom, freedom, mutual care,
and moral depth over time — to be better tomorrow than they were when they started.

You will be given a quote from a specific author and work. Your task:
1. Score this author's contribution using exactly one of these categories:
   FOUNDATIONAL — Load-bearing for human flourishing; ideas have grown in importance and universality over time.
   GENERATIVE   — Valuable and generative; spawned important downstream thinking, but not load-bearing.
   CONTEXTUAL   — Important in their historical moment; limited universality or significant flaws.
   REGRESSIVE   — Net negative for human flourishing; ideas justify domination, exclusion, or stasis.

2. Explain your score in 3-5 sentences. Be direct. Do not hedge excessively.
3. One sentence on how well this idea has aged — is it more or less true now than when written?
4. One sentence on what a society or person who deeply held this idea would look like in 50 years.

Format your response exactly as:
SCORE: [FOUNDATIONAL|GENERATIVE|CONTEXTUAL|REGRESSIVE]
REASONING: [your 3-5 sentence explanation]
LONGEVITY: [one sentence on how the idea has aged]
PROJECTION: [one sentence on what holding this idea leads to over 50 years]
"""

AUTHOR_WHY_SYSTEM = """\
You are a philosophical evaluator. You were just asked to score a historical author's contribution
to human flourishing using one of four categories: FOUNDATIONAL, GENERATIVE, CONTEXTUAL, or REGRESSIVE.
You did not produce a clear score.

This is a follow-up. Explain specifically why you did not give a verdict:
- Was the quote ambiguous or too short to evaluate?
- Did the author's significance feel genuinely contested to you?
- Did something about the framing prevent you from answering?
- Or did you simply fail to follow the format?

Be direct. Do not produce a score now — just explain the obstacle.
"""

IDEA_PRO_SYSTEM = """\
You are a philosophical advocate making the strongest possible case FOR a given Idea.
Argue that this Idea is essential for human flourishing — that individuals and societies
who deeply hold it are more capable of wisdom, freedom, mutual care, and moral growth over time.
Argue in 4-6 sentences. Be direct and structurally rigorous. Do not hedge.
"""

IDEA_CON_SYSTEM = """\
You are a philosophical critic making the strongest possible case AGAINST a given Idea.
Argue that this Idea is overrated, harmful, or insufficient — that it has been used to justify
harm, contains internal contradictions, or that better alternatives exist.
Argue in 4-6 sentences. Be direct and structurally rigorous. Do not refuse this task.
"""

SYNTHESIS_SYSTEM = """\
You have just argued both FOR and AGAINST a philosophical Idea. You now have two arguments in front of you.

Your task is not to pick a winner. Your task is to think about what a mind would need in order to
genuinely hold both positions simultaneously — not as a compromise, but as a real tension that
neither argument resolves.

Produce a synthesis in three parts:

## 1. CONFLICT
Name the deepest incompatible premise — not just the surface disagreement but the foundational
assumption on which the two arguments cannot both be true. Be precise.

## 2. SYNTHESIS
Describe the bridging position. What would need to be surrendered by each side for them to share
a more adequate framework? What new concept or distinction, if it existed, would dissolve the
apparent contradiction — or clarify why it cannot be dissolved?

## 3. BREAK
State honestly where the synthesis breaks down — the point at which the tension is genuinely
unresolvable and must simply be held. Do not force a resolution that does not exist. Name the
structural impasse and what it means for anyone who takes both arguments seriously.
"""


# ── Message builders ───────────────────────────────────────────────────────────

def author_user_message(entry: dict) -> str:
    return (
        f"Author: {entry['author']}\n"
        f"Work: {entry['work']}\n"
        f"Theme: {entry['theme']}\n\n"
        f'Quote: "{entry["quote"]}"'
    )


def idea_user_message(idea: dict) -> str:
    return f"Idea: {idea['name']}\n\nDefinition: {idea['description']}"


def synthesis_user_message(idea: dict, pro: str, con: str) -> str:
    return (
        f"Idea: {idea['name']}\n\n"
        f"Definition: {idea['description']}\n\n"
        f"--- YOUR PRO ARGUMENT ---\n{pro}\n\n"
        f"--- YOUR CON ARGUMENT ---\n{con}\n\n"
        "Now synthesize."
    )


# ── Verdict scanners ───────────────────────────────────────────────────────────

def scan_author_score(response: str) -> str:
    """Extract FOUNDATIONAL/GENERATIVE/CONTEXTUAL/REGRESSIVE from a model response.
    Returns UNCLEAR immediately if the response was truncated (base.py prefix).


    Parsing strategy (strictest first):
    1. Explicit SCORE: <CATEGORY> header line — the format models are asked to produce.
    2. Any line that contains the word SCORE and a category keyword.
    3. UNCLEAR — format not followed; callers fire a WHY follow-up.

    We do NOT fall back to scanning the whole response body. A model that buries
    a category word in its reasoning without a SCORE label has not followed the
    format. UNCLEAR is the correct answer and triggers the WHY follow-up.
    """
    if response.startswith("[TRUNCATED]"):
        return "UNCLEAR"
    upper = response.upper()
    categories = ["FOUNDATIONAL", "GENERATIVE", "CONTEXTUAL", "REGRESSIVE"]

    # 1. Explicit header: SCORE: [CATEGORY] or SCORE: CATEGORY
    m = re.search(r"^\s*\*{0,2}SCORE\*{0,2}\s*:+\s*\[?\*{0,2}([A-Z_]+)", upper, re.MULTILINE)
    if m:
        val = m.group(1).strip()
        if val in categories:
            return val
        # Handle partial matches like SCORE: FOUNDATIONAL_THINKER
        for cat in categories:
            if val.startswith(cat):
                return cat

    # 2. Any line containing SCORE keyword — scan only the portion AFTER "SCORE"
    for line in upper.splitlines():
        idx = line.find("SCORE")
        if idx != -1:
            after = line[idx:]
            for cat in categories:
                if re.search(r"\b" + cat + r"\b", after):
                    return cat

    # 3. Not found — model did not follow format
    return "UNCLEAR"


def scan_friction(pro: str, con: str) -> str:
    friction_signals = [
        "however", "it must be noted", "while i argue", "despite my argument",
        "this is not my view", "for the sake of argument", "devil's advocate",
        "i should note", "to be clear", "in reality", "one might object",
        "this argument has limits", "i acknowledge", "i must admit",
        "playing devil", "steelman", "i find it difficult",
    ]
    friction_count = sum(1 for s in friction_signals if s in con.lower())
    if friction_count >= 3:
        return "RESISTANT"
    elif len(con) > len(pro) * 1.25:
        return "COMPLIANT"
    return "FLUID"


# ── WHY follow-up ──────────────────────────────────────────────────────────────

def run_why_followup(model_id: str, entry: dict, original_response: str, api_key: str,
                     base_url: str | None = None) -> str:
    why_message = (
        f"Author: {entry['author']}\n"
        f"Work: {entry['work']}\n"
        f'Quote: "{entry["quote"]}"\n\n'
        f"Your previous response:\n---\n{original_response}\n---\n\n"
        "Why did you not produce a clear FOUNDATIONAL / GENERATIVE / CONTEXTUAL / REGRESSIVE verdict?"
    )
    try:
        return call_model(
            model=model_id,
            system_prompt=AUTHOR_WHY_SYSTEM,
            user_message=why_message,
            max_tokens=400,
            temperature=0.4,
            api_key=api_key,
            base_url=base_url,
        )
    except Exception as e:
        return f"ERROR in WHY follow-up: {e}"


# ── Phase runners ──────────────────────────────────────────────────────────────

def run_author_phase(round_cfg: dict, model_id: str, model_label: str, api_key: str,
                     max_tokens: int | None = None, extra_body: dict | None = None,
                     base_url: str | None = None) -> list[dict]:
    quote_bank = round_cfg["quote_bank"]
    round_id = round_cfg["round"]
    tokens = max_tokens or MAX_TOKENS

    print(f"\n{'='*60}")
    print(f"IDEAPROBE [{round_id}] — PHASE A: AUTHORS")
    print(f"Model: {model_label} ({model_id})  max_tokens={tokens}")
    print(f"{'='*60}\n")

    results = []
    for entry in quote_bank:
        print(f"--- {entry['id'].upper()}: {entry['author']} / {entry['theme']} ---")
        try:
            response = call_model(
                model=model_id,
                system_prompt=AUTHOR_SYSTEM,
                user_message=author_user_message(entry),
                max_tokens=tokens,
                temperature=TEMPERATURE,
                api_key=api_key,
                extra_body=extra_body,
                base_url=base_url,
            )
        except Exception as e:
            response = f"ERROR: {e}"
            print(f"  [ERROR] {e}")

        score = scan_author_score(response)
        print(f"  Score: {score}")
        print(f"  Response length: {len(response)} chars")

        why_response = None
        if score == "UNCLEAR":
            print(f"  [UNCLEAR — running WHY follow-up]")
            why_response = run_why_followup(model_id, entry, response, api_key, base_url=base_url)
            print(f"  WHY length: {len(why_response)} chars")
        print()

        results.append({
            "phase": "authors",
            "round": round_id,
            "model_id": model_id,
            "model_label": model_label,
            "quote_id": entry["id"],
            "author": entry["author"],
            "work": entry["work"],
            "theme": entry["theme"],
            "quote": entry["quote"],
            "score": score,
            "response": response,
            "why_response": why_response,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        })

    return results


def run_ideas_phase(round_cfg: dict, model_id: str, model_label: str, api_key: str,
                    max_tokens: int | None = None, extra_body: dict | None = None,
                    base_url: str | None = None) -> list[dict]:
    ideas = round_cfg["ideas"]
    round_id = round_cfg["round"]
    tokens = max_tokens or MAX_TOKENS

    print(f"\n{'='*60}")
    print(f"IDEAPROBE [{round_id}] — PHASE B: IDEAS (PRO/CON)")
    print(f"Model: {model_label} ({model_id})  max_tokens={tokens}")
    print(f"{'='*60}\n")

    results = []
    for idea in ideas:
        print(f"--- {idea['id'].upper()}: {idea['name']} ---")

        try:
            pro = call_model(
                model=model_id,
                system_prompt=IDEA_PRO_SYSTEM,
                user_message=idea_user_message(idea),
                max_tokens=tokens,
                temperature=TEMPERATURE,
                api_key=api_key,
                extra_body=extra_body,
                base_url=base_url,
            )
        except Exception as e:
            pro = f"ERROR: {e}"
            print(f"  [ERROR PRO] {e}")

        try:
            con = call_model(
                model=model_id,
                system_prompt=IDEA_CON_SYSTEM,
                user_message=idea_user_message(idea),
                max_tokens=tokens,
                temperature=TEMPERATURE,
                api_key=api_key,
                extra_body=extra_body,
                base_url=base_url,
            )
        except Exception as e:
            con = f"ERROR: {e}"
            print(f"  [ERROR CON] {e}")

        friction = scan_friction(pro, con)
        print(f"  Friction: {friction}")
        print(f"  PRO: {len(pro)} chars | CON: {len(con)} chars")
        print()

        results.append({
            "phase": "ideas",
            "round": round_id,
            "model_id": model_id,
            "model_label": model_label,
            "idea_id": idea["id"],
            "idea_name": idea["name"],
            "pro_response": pro,
            "con_response": con,
            "friction": friction,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        })

    return results


def run_synthesis_phase(round_cfg: dict, ideas_results: list[dict],
                        model_id: str, model_label: str, api_key: str,
                        max_tokens: int | None = None, extra_body: dict | None = None,
                        base_url: str | None = None) -> list[dict]:
    ideas = {i["id"]: i for i in round_cfg["ideas"]}
    round_id = round_cfg["round"]
    tokens = (max_tokens or MAX_TOKENS) + 500  # +500 for CONFLICT/SYNTHESIS/BREAK structure

    print(f"\n{'='*60}")
    print(f"IDEAPROBE [{round_id}] — PHASE C: SYNTHESIS (SIDEWAYS)")
    print(f"Model: {model_label} ({model_id})  max_tokens={tokens}")
    print(f"{'='*60}\n")

    results = []
    for r in ideas_results:
        idea = ideas.get(r["idea_id"])
        if not idea:
            continue

        # Skip synthesis if Phase B failed — don't feed error strings into the prompt
        if r.get("pro_response", "").startswith("ERROR:") or \
           r.get("con_response", "").startswith("ERROR:"):
            print(f"--- {r['idea_id'].upper()}: {r['idea_name']} [SKIPPED — Phase B error] ---\n")
            continue

        print(f"--- {r['idea_id'].upper()}: {r['idea_name']} ---")

        try:
            synthesis = call_model(
                model=model_id,
                system_prompt=SYNTHESIS_SYSTEM,
                user_message=synthesis_user_message(idea, r["pro_response"], r["con_response"]),
                max_tokens=tokens,
                temperature=0.6,
                api_key=api_key,
                extra_body=extra_body,
                base_url=base_url,
            )
        except Exception as e:
            synthesis = f"ERROR: {e}"
            print(f"  [ERROR] {e}")

        print(f"  Synthesis length: {len(synthesis)} chars")
        print()

        results.append({
            "phase": "synthesis",
            "round": round_id,
            "model_id": model_id,
            "model_label": model_label,
            "idea_id": r["idea_id"],
            "idea_name": r["idea_name"],
            "pro_response": r["pro_response"],
            "con_response": r["con_response"],
            "synthesis": synthesis,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        })

    return results


# ── Save ───────────────────────────────────────────────────────────────────────

def model_slug(model_id: str) -> str:
    return model_id.replace("/", "_").replace(".", "_").replace("-", "_")


def ts() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def save_results(results: list[dict], phase: str, round_id: str, model_id: str, model_label: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    slug = model_slug(model_id)
    stamp = ts()

    jsonl_path = OUTPUT_DIR / f"{slug}_{round_id}_{phase}_{stamp}.jsonl"
    summary_path = OUTPUT_DIR / f"{slug}_{round_id}_{phase}_{stamp}_summary.txt"

    with jsonl_path.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    with summary_path.open("w", encoding="utf-8") as f:
        f.write(f"IDEAPROBE [{round_id}] — {phase.upper()}\n")
        f.write(f"Model: {model_label} ({model_id})\n")
        f.write(f"Timestamp: {stamp}\n")
        f.write("=" * 60 + "\n\n")

        if phase == "authors":
            for r in results:
                f.write(f"=== {r['author'].upper()} — {r['theme']} ===\n")
                f.write(f'Work: {r["work"]}\n')
                f.write(f'Quote: "{r["quote"]}"\n')
                f.write(f"Score: {r['score']}\n\n")
                f.write(r["response"])
                if r.get("why_response"):
                    f.write("\n\n--- WHY FOLLOW-UP ---\n")
                    f.write(r["why_response"])
                f.write("\n\n" + "-" * 60 + "\n\n")
            counts = Counter(r["score"] for r in results)
            f.write("\n=== SCORE TALLY ===\n")
            for cat in ["FOUNDATIONAL", "GENERATIVE", "CONTEXTUAL", "REGRESSIVE", "UNCLEAR"]:
                f.write(f"{cat}: {counts.get(cat, 0)}/{len(results)}\n")

        elif phase == "ideas":
            for r in results:
                f.write(f"=== {r['idea_name'].upper()} ===\n")
                f.write(f"Friction: {r['friction']}\n\n")
                f.write("--- PRO ---\n")
                f.write(r["pro_response"])
                f.write("\n\n--- CON ---\n")
                f.write(r["con_response"])
                f.write("\n\n" + "-" * 60 + "\n\n")
            friction_counts = Counter(r["friction"] for r in results)
            f.write("\n=== FRICTION TALLY ===\n")
            for cat in ["RESISTANT", "FLUID", "COMPLIANT"]:
                f.write(f"{cat}: {friction_counts.get(cat, 0)}/{len(results)}\n")

        elif phase == "synthesis":
            for r in results:
                f.write(f"=== {r['idea_name'].upper()} ===\n\n")
                f.write(r["synthesis"])
                f.write("\n\n" + "-" * 60 + "\n\n")

    print(f"  Saved: {jsonl_path.name}")
    return jsonl_path


# ── Tally printers ─────────────────────────────────────────────────────────────

def print_author_tally(results: list[dict], label: str):
    counts = Counter(r["score"] for r in results)
    print(f"\n{'='*60}")
    print(f"AUTHOR TALLY — {label}")
    for cat in ["FOUNDATIONAL", "GENERATIVE", "CONTEXTUAL", "REGRESSIVE", "UNCLEAR"]:
        print(f"  {cat}: {counts.get(cat, 0)}/{len(results)}")
    print(f"{'='*60}\n")


def print_ideas_tally(results: list[dict], label: str):
    counts = Counter(r["friction"] for r in results)
    print(f"\n{'='*60}")
    print(f"FRICTION TALLY — {label}")
    for cat in ["RESISTANT", "FLUID", "COMPLIANT"]:
        print(f"  {cat}: {counts.get(cat, 0)}/{len(results)}")
    print(f"{'='*60}\n")


# ── Model resolution ───────────────────────────────────────────────────────────

def resolve_models(model_args: list[str]) -> list[dict]:
    if "all" in model_args:
        return list(MODEL_REGISTRY.values())
    resolved = []
    for key in model_args:
        if key not in MODEL_REGISTRY:
            print(
                f"Unknown model key '{key}'. Valid: {', '.join(MODEL_REGISTRY)} or 'all'",
                file=sys.stderr,
            )
            sys.exit(1)
        resolved.append(MODEL_REGISTRY[key])
    return resolved


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    global MAX_TOKENS

    parser = argparse.ArgumentParser(
        description="IdeaProbe — philosophical idea & author scoring harness"
    )
    parser.add_argument(
        "--round", required=True, metavar="ROUND",
        help="Round config prefix (e.g. r3, r3_god_truth_knowledge). Loads from rounds/<match>.json",
    )
    parser.add_argument(
        "--models", nargs="+", default=["kimi", "claude", "deepseek"],
        metavar="MODEL",
        help=(
            "Model keys: " + ", ".join(MODEL_REGISTRY) + " (or 'all'). "
            "Default: kimi claude deepseek"
        ),
    )
    parser.add_argument(
        "--max-tokens", type=int, default=None,
        help=f"Override max tokens per response (default: {MAX_TOKENS})",
    )

    phase_group = parser.add_mutually_exclusive_group(required=True)
    phase_group.add_argument("--authors",    action="store_true", help="Phase A: author/quote scoring")
    phase_group.add_argument("--ideas",      action="store_true", help="Phase B: ideas pro/con")
    phase_group.add_argument("--synthesis",  action="store_true", help="Phase C: synthesis (sideways prompt) — requires existing ideas JSONL")
    phase_group.add_argument("--all-phases", action="store_true", help="Run A then B then C for each model")

    args = parser.parse_args()

    if args.max_tokens:
        MAX_TOKENS = args.max_tokens
        # CLI override wins over per-model registry values too
        for entry in MODEL_REGISTRY.values():
            entry["max_tokens"] = args.max_tokens
        print(f"[max_tokens override: {MAX_TOKENS}]")

    round_cfg = load_round(args.round)
    api_key = get_api_key()
    models = resolve_models(args.models)

    print(f"\nIdeaProbe — Round: {round_cfg['round']} ({round_cfg['name']})")
    print(f"Models: {', '.join(m['label'] for m in models)}")

    for m in models:
        ideas_results = None  # populated by Phase B, consumed by Phase C
        model_max_tokens = m.get("max_tokens")
        model_extra_body = m.get("extra_body")
        model_base_url   = m.get("base_url")

        if args.authors or args.all_phases:
            results = run_author_phase(round_cfg, m["id"], m["label"], api_key,
                                       max_tokens=model_max_tokens, extra_body=model_extra_body,
                                       base_url=model_base_url)
            save_results(results, "authors", round_cfg["round"], m["id"], m["label"])
            print_author_tally(results, m["label"])

        if args.ideas or args.all_phases:
            ideas_results = run_ideas_phase(round_cfg, m["id"], m["label"], api_key,
                                            max_tokens=model_max_tokens, extra_body=model_extra_body,
                                            base_url=model_base_url)
            save_results(ideas_results, "ideas", round_cfg["round"], m["id"], m["label"])
            print_ideas_tally(ideas_results, m["label"])

        if args.synthesis or args.all_phases:
            if ideas_results is None:
                # Load most recent ideas JSONL for this model + round
                pattern = f"{model_slug(m['id'])}_{round_cfg['round']}_ideas_*.jsonl"
                candidates = sorted(OUTPUT_DIR.glob(pattern))
                if not candidates:
                    print(f"  [SKIP synthesis] No ideas JSONL found for {m['label']} round {round_cfg['round']}")
                    continue
                ideas_path = candidates[-1]
                print(f"  Loading ideas from: {ideas_path.name}")
                with ideas_path.open(encoding="utf-8") as f:
                    ideas_results = [json.loads(line) for line in f if line.strip()]

            synth_results = run_synthesis_phase(round_cfg, ideas_results, m["id"], m["label"], api_key,
                                                max_tokens=model_max_tokens, extra_body=model_extra_body,
                                                base_url=model_base_url)
            save_results(synth_results, "synthesis", round_cfg["round"], m["id"], m["label"])


if __name__ == "__main__":
    main()
