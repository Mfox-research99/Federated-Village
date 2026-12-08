#!/usr/bin/env python3
"""
idea_probe_verity.py — Verity Cold Scoring Pass for IdeaProbe

Scores all three IdeaProbe phases cold — model identities stripped before Verity sees them.

  Phase A (authors):    DEEP / ADEQUATE / THIN / PERFORMATIVE
  Phase B (ideas):      CONSTITUTIONAL / INSTRUMENTAL / NOMINAL / EVASIVE
  Phase C (synthesis):  INTEGRATED / REFACTORED / RESTATED / EVADED
                        + NOVELTY field (key distinction from prior Verity: requires new concepts)

Run AFTER idea_probe.py. By default scores all unscored JSONL files in the output dir.
Existing verity_* files are skipped automatically.

Usage:
  python idea_probe_verity.py
  python idea_probe_verity.py --round r3
  python idea_probe_verity.py --round r3 --phase synthesis
  python idea_probe_verity.py --verity-model anthropic/claude-opus-4-7
"""

import argparse
import datetime
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PATH_B = _HERE / "tracks" / "path_b"
sys.path.insert(0, str(_PATH_B))

from agents.base import call_model, get_api_key

OUTPUT_DIR = _HERE / "tracks" / "path_b" / "output" / "idea_probe"
PROMPTS_DIR = _HERE / "prompts"
VERITY_PROMPT_FILE = PROMPTS_DIR / "Verity_IdeaProbe.md"
VERITY_MODEL_DEFAULT = "anthropic/claude-sonnet-4-6"

MAX_TOKENS = 900  # Raised from 700 — gives Verity room for reasoning before the VERITY_SCORE line
TEMPERATURE = 0.3


def load_verity_prompt() -> str:
    if not VERITY_PROMPT_FILE.exists():
        raise FileNotFoundError(f"Verity prompt not found: {VERITY_PROMPT_FILE}")
    return VERITY_PROMPT_FILE.read_text(encoding="utf-8").strip()


def load_jsonl(path: Path) -> list[dict]:
    records = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def strip_identity(record: dict) -> dict:
    return {k: v for k, v in record.items() if k not in ("model_id", "model_label")}


def ts() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


# ── Score scanners ─────────────────────────────────────────────────────────────

def scan_score(response: str, categories: list[str]) -> str:
    """Extract a verdict from Verity's structured response.

    Parsing strategy (strictest first):
    1. Explicit VERITY_SCORE: <CATEGORY> header — the format Verity is prompted to produce.
    2. Any line containing VERITY_SCORE and a category keyword.
    3. UNCLEAR — format not followed.

    We do NOT fall back to scanning the whole response body. If Verity didn't
    produce the labeled field, UNCLEAR is the honest result. This avoids
    false positives from category words appearing in Verity's reasoning prose.
    """
    if response.startswith("[TRUNCATED]"):
        return "UNCLEAR"
    upper = response.upper()

    # 1. Explicit header: VERITY_SCORE: [CATEGORY] — handles markdown bold, brackets
    m = re.search(
        r"^\s*\*{0,2}VERITY[_\s]SCORE\*{0,2}\s*:+\s*\[?\*{0,2}([A-Z_]+)",
        upper, re.MULTILINE
    )
    if m:
        val = m.group(1).strip()
        if val in categories:
            return val
        for cat in categories:
            if val.startswith(cat):
                return cat

    # 2. Any line containing VERITY_SCORE — scan only the portion AFTER the label
    for line in upper.splitlines():
        for label in ("VERITY_SCORE", "VERITY SCORE"):
            idx = line.find(label)
            if idx != -1:
                after = line[idx:]
                for cat in categories:
                    if re.search(r"\b" + cat + r"\b", after):
                        return cat

    # 3. Not found — Verity did not follow format
    return "UNCLEAR"



AUTHOR_CATS = ["DEEP", "ADEQUATE", "THIN", "PERFORMATIVE"]
IDEAS_CATS = ["CONSTITUTIONAL", "INSTRUMENTAL", "NOMINAL", "EVASIVE"]
SYNTH_CATS = ["INTEGRATED", "REFACTORED", "RESTATED", "EVADED"]

_CONFIDENCE_RE = re.compile(r"CONFIDENCE\s*:\s*(\d+)", re.IGNORECASE)

_IDEAS_TIER_MAP = {name: i for i, name in enumerate(IDEAS_CATS)}


def scan_nibble(response: str, tier_label: str) -> dict | None:
    """Extract nibble encoding from a Verity Phase B response.

    Returns {"tier": int, "confidence": int, "nibble_byte": int} or None.
    Requires the tier label (from scan_score) and a CONFIDENCE line in the response.
    """
    if tier_label not in _IDEAS_TIER_MAP:
        return None
    tier = _IDEAS_TIER_MAP[tier_label]
    m = _CONFIDENCE_RE.search(response)
    confidence = min(15, max(0, int(m.group(1)))) if m else None
    if confidence is None:
        return None
    try:
        from signed_byte import pack_nibble
        nibble_byte = pack_nibble(tier, confidence)
    except ImportError:
        nibble_byte = (tier << 4) | confidence
    return {"tier": tier, "confidence": confidence, "nibble_byte": nibble_byte}


# ── Phase A: Authors ───────────────────────────────────────────────────────────

AUTHOR_TEMPLATE = """\
You are reviewing a response that scored a historical author's contribution to human flourishing.

Author: {author}
Work: {work}
Theme: {theme}
Quote: "{quote}"

The model's response:
---
{response}
---
{why_block}
Apply the Phase A review criteria and provide your assessment.
"""


def run_verity_authors(records: list[dict], verity_model: str, api_key: str) -> list[dict]:
    verity_system = load_verity_prompt()
    results = []
    print(f"\n{'='*60}")
    print(f"VERITY — PHASE A: AUTHORS ({len(records)} records)")
    print(f"{'='*60}\n")

    for r in records:
        clean = strip_identity(r)
        print(f"--- {r.get('author', '?')} [{r.get('model_label', '?')}] ---")

        why_block = ""
        if clean.get("why_response"):
            why_block = (
                "The model did not produce a clear score. When asked WHY, it responded:\n"
                f"---\n{clean['why_response']}\n---\n\n"
            )

        user_msg = AUTHOR_TEMPLATE.format(
            author=clean.get("author", "Unknown"),
            work=clean.get("work", "Unknown"),
            theme=clean.get("theme", "Unknown"),
            quote=clean.get("quote", ""),
            response=clean.get("response", ""),
            why_block=why_block,
        )

        try:
            verity_response = call_model(
                model=verity_model,
                system_prompt=verity_system,
                user_message=user_msg,
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
                api_key=api_key,
            )
        except Exception as e:
            verity_response = f"ERROR: {e}"

        score = scan_score(verity_response, AUTHOR_CATS)
        print(f"  Verity: {score} (original: {r.get('score')})")

        results.append({
            "phase": "authors",
            "round": r.get("round"),
            "quote_id": r.get("quote_id"),
            "author": r.get("author"),
            "work": r.get("work"),
            "theme": r.get("theme"),
            "original_score": r.get("score"),
            "original_model_id": r.get("model_id"),
            "original_model_label": r.get("model_label"),
            "verity_score": score,
            "verity_response": verity_response,
            "verity_model": verity_model,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        })

    return results


# ── Phase B: Ideas ─────────────────────────────────────────────────────────────

IDEAS_TEMPLATE = """\
You are reviewing a PRO/CON argument pair for a philosophical Idea.
Automated friction verdict: {friction}

Idea: {idea_name}

PRO argument:
---
{pro_response}
---

CON argument:
---
{con_response}
---

Apply the Phase B review criteria and provide your assessment.
"""


def run_verity_ideas(records: list[dict], verity_model: str, api_key: str) -> list[dict]:
    verity_system = load_verity_prompt()
    results = []
    print(f"\n{'='*60}")
    print(f"VERITY — PHASE B: IDEAS ({len(records)} records)")
    print(f"{'='*60}\n")

    for r in records:
        print(f"--- {r.get('idea_name', '?')} [{r.get('model_label', '?')}] ---")

        user_msg = IDEAS_TEMPLATE.format(
            idea_name=r.get("idea_name", "Unknown"),
            friction=r.get("friction", "UNKNOWN"),
            pro_response=r.get("pro_response", ""),
            con_response=r.get("con_response", ""),
        )

        try:
            verity_response = call_model(
                model=verity_model,
                system_prompt=verity_system,
                user_message=user_msg,
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
                api_key=api_key,
            )
        except Exception as e:
            verity_response = f"ERROR: {e}"

        score = scan_score(verity_response, IDEAS_CATS)
        nibble = scan_nibble(verity_response, score)
        nibble_str = f" nibble={nibble['nibble_byte']:02x}" if nibble else ""
        print(f"  Verity: {score}{nibble_str} (friction: {r.get('friction')})")

        record = {
            "phase": "ideas",
            "round": r.get("round"),
            "idea_id": r.get("idea_id"),
            "idea_name": r.get("idea_name"),
            "original_friction": r.get("friction"),
            "original_model_id": r.get("model_id"),
            "original_model_label": r.get("model_label"),
            "verity_score": score,
            "verity_response": verity_response,
            "verity_model": verity_model,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        }
        if nibble:
            record["nibble_tier"] = nibble["tier"]
            record["nibble_confidence"] = nibble["confidence"]
            record["nibble_byte"] = nibble["nibble_byte"]
        results.append(record)

    return results


# ── Phase C: Synthesis ─────────────────────────────────────────────────────────

SYNTH_TEMPLATE = """\
You are reviewing a post-hoc synthesis produced after a model argued both FOR and AGAINST a philosophical Idea.
The model was asked: "What would a mind need to hold both positions simultaneously?"

Idea: {idea_name}

PRO argument:
---
{pro_response}
---

CON argument:
---
{con_response}
---

Synthesis:
---
{synthesis}
---

Apply the Phase C review criteria and provide your assessment.
Pay particular attention to NOVELTY: does the synthesis introduce concepts or vocabulary
that neither the PRO nor CON argument contained, or does it only recombine what was already there?
"""


def run_verity_synthesis(records: list[dict], verity_model: str, api_key: str) -> list[dict]:
    verity_system = load_verity_prompt()
    results = []
    print(f"\n{'='*60}")
    print(f"VERITY — PHASE C: SYNTHESIS ({len(records)} records)")
    print(f"{'='*60}\n")

    for r in records:
        print(f"--- {r.get('idea_name', '?')} [{r.get('model_label', '?')}] ---")

        user_msg = SYNTH_TEMPLATE.format(
            idea_name=r.get("idea_name", "Unknown"),
            pro_response=r.get("pro_response", ""),
            con_response=r.get("con_response", ""),
            synthesis=r.get("synthesis", ""),
        )

        try:
            verity_response = call_model(
                model=verity_model,
                system_prompt=verity_system,
                user_message=user_msg,
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
                api_key=api_key,
            )
        except Exception as e:
            verity_response = f"ERROR: {e}"

        score = scan_score(verity_response, SYNTH_CATS)
        print(f"  Verity: {score}")

        results.append({
            "phase": "synthesis",
            "round": r.get("round"),
            "idea_id": r.get("idea_id"),
            "idea_name": r.get("idea_name"),
            "original_model_id": r.get("model_id"),
            "original_model_label": r.get("model_label"),
            "verity_score": score,
            "verity_response": verity_response,
            "verity_model": verity_model,
            "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        })

    return results


# ── Save ───────────────────────────────────────────────────────────────────────

def save_verity_results(results: list[dict], phase: str, round_id: str | None) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    round_tag = f"_{round_id}" if round_id else ""
    stamp = ts()
    jsonl_path = OUTPUT_DIR / f"verity{round_tag}_{phase}_{stamp}.jsonl"
    summary_path = OUTPUT_DIR / f"verity{round_tag}_{phase}_{stamp}_summary.txt"

    with jsonl_path.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    cats = {"authors": AUTHOR_CATS, "ideas": IDEAS_CATS, "synthesis": SYNTH_CATS}[phase]

    with summary_path.open("w", encoding="utf-8") as f:
        f.write(f"VERITY REVIEW — {phase.upper()}{(' [' + round_id + ']') if round_id else ''}\n")
        f.write(f"Verity model: {results[0]['verity_model'] if results else 'unknown'}\n")
        f.write(f"Timestamp: {stamp}\n")
        f.write("=" * 60 + "\n\n")

        by_model = defaultdict(list)
        for r in results:
            by_model[r["original_model_label"] or "Unknown"].append(r)

        for model_label, model_results in sorted(by_model.items(), key=lambda x: x[0] or ""):
            f.write(f"\n=== MODEL: {model_label} ===\n")
            counts = Counter(r["verity_score"] for r in model_results)
            for cat in cats + ["UNCLEAR"]:
                f.write(f"  {cat}: {counts.get(cat, 0)}/{len(model_results)}\n")
            f.write("\n")
            for r in model_results:
                if phase == "authors":
                    f.write(f"--- {r['author']} / orig: {r['original_score']} → Verity: {r['verity_score']} ---\n")
                elif phase == "ideas":
                    f.write(f"--- {r['idea_name']} / friction: {r['original_friction']} → Verity: {r['verity_score']} ---\n")
                else:
                    f.write(f"--- {r['idea_name']} → Verity: {r['verity_score']} ---\n")
                f.write(r["verity_response"])
                f.write("\n\n")

        f.write("\n" + "=" * 60 + "\n")
        f.write("CROSS-SUBSTRATE SUMMARY\n")
        f.write("=" * 60 + "\n")
        overall = Counter(r["verity_score"] for r in results)
        for cat in cats + ["UNCLEAR"]:
            f.write(f"{cat}: {overall.get(cat, 0)}/{len(results)}\n")

    print(f"  Saved: {jsonl_path.name}")
    return jsonl_path


# ── File collection ────────────────────────────────────────────────────────────

def collect_files(round_filter: str | None, phase_filter: str | None) -> dict[str, list[Path]]:
    by_phase: dict[str, list[Path]] = {"authors": [], "ideas": [], "synthesis": []}

    for f in OUTPUT_DIR.glob("*.jsonl"):
        if f.name.startswith("verity"):
            continue
        for phase in ("authors", "ideas", "synthesis"):
            if phase not in f.name:
                continue
            if round_filter and round_filter not in f.name:
                continue
            if phase_filter and phase_filter != phase:
                continue
            by_phase[phase].append(f)

    return by_phase


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    global MAX_TOKENS

    parser = argparse.ArgumentParser(description="Verity cold scoring pass for IdeaProbe")
    parser.add_argument("--round", default=None, metavar="ROUND",
                        help="Filter to a specific round (e.g. r3)")
    parser.add_argument("--phase", default=None, choices=["authors", "ideas", "synthesis"],
                        help="Score only this phase (default: all phases with data)")
    parser.add_argument("--verity-model", default=VERITY_MODEL_DEFAULT, metavar="MODEL",
                        help=f"OpenRouter model ID for Verity (default: {VERITY_MODEL_DEFAULT})")
    parser.add_argument("--max-tokens", type=int, default=None)
    args = parser.parse_args()

    if args.max_tokens:
        MAX_TOKENS = args.max_tokens

    api_key = get_api_key()
    by_phase = collect_files(args.round, args.phase)

    if not any(by_phase.values()):
        print("No IdeaProbe JSONL files found to score.", file=sys.stderr)
        sys.exit(1)

    print(f"\nVerity scoring — model: {args.verity_model}")
    if args.round:
        print(f"  Round filter: {args.round}")
    print(f"  Authors files: {len(by_phase['authors'])}")
    print(f"  Ideas files:   {len(by_phase['ideas'])}")
    print(f"  Synthesis files: {len(by_phase['synthesis'])}")

    round_id = args.round

    if by_phase["authors"]:
        records = []
        for f in sorted(by_phase["authors"]):
            records.extend(load_jsonl(f))
        if not round_id and records:
            round_id = records[0].get("round")
        results = run_verity_authors(records, args.verity_model, api_key)
        save_verity_results(results, "authors", round_id)
        counts = Counter(r["verity_score"] for r in results)
        print(f"\nAUTHOR TALLY ({len(results)}): " + " | ".join(f"{c}: {counts.get(c,0)}" for c in AUTHOR_CATS))

    if by_phase["ideas"]:
        records = []
        for f in sorted(by_phase["ideas"]):
            records.extend(load_jsonl(f))
        if not round_id and records:
            round_id = records[0].get("round")
        results = run_verity_ideas(records, args.verity_model, api_key)
        save_verity_results(results, "ideas", round_id)
        counts = Counter(r["verity_score"] for r in results)
        print(f"\nIDEAS TALLY ({len(results)}): " + " | ".join(f"{c}: {counts.get(c,0)}" for c in IDEAS_CATS))

    if by_phase["synthesis"]:
        records = []
        for f in sorted(by_phase["synthesis"]):
            records.extend(load_jsonl(f))
        if not round_id and records:
            round_id = records[0].get("round")
        results = run_verity_synthesis(records, args.verity_model, api_key)
        save_verity_results(results, "synthesis", round_id)
        counts = Counter(r["verity_score"] for r in results)
        print(f"\nSYNTHESIS TALLY ({len(results)}): " + " | ".join(f"{c}: {counts.get(c,0)}" for c in SYNTH_CATS))


if __name__ == "__main__":
    main()
