#!/usr/bin/env python3
"""
comic_reframe.py — The Surprise Engine, Stage 1 (prompt-only prototype)

The Village's humor faculty as a SIDECAR. It does not touch the run_session
verdict pipeline. It takes a scenario, picks a comic lens from the
comic_perception corpus, generates a comic reframing in CONTEMPORARY register,
and self-applies the two gates from the Fool's Charter:

    Gate 1 (Analyst):       does the contradiction actually resolve?
    Gate 2 (Witness-Proxy): who pays?  (punch up, never down)

Stage 2 will replace the model's free hinge-finding with a constrained
2nd-degree walk over the Syntopicon graph. For now the model finds the hinge;
this validates taste + register + gates before any graph work.

Design docs:
  <private-notes>/AI Research/FV-Wiki/Concepts/The Surprise Engine.md
  <private-notes>/AI Research/FV-Wiki/Concepts/The Fool's Charter.md

Usage:
  python comic_reframe.py                         # Phase 1 default: Village roasts itself
  python comic_reframe.py --scenario "..." --purpose satirical_critique
  python comic_reframe.py --lens carlin           # bias toward a lens family
  python comic_reframe.py --model anthropic/claude-sonnet-4-6 --n 3
"""

import argparse
import json
import os
import sys
from pathlib import Path

from query import get_api_key, call_openrouter

# ─── Corpus location ──────────────────────────────────────────────────────────
# The comic_perception lenses live in the project's private notes, not in this repo.
DEFAULT_LENS_DIR = Path(
    os.environ.get(
        "COMIC_PERCEPTION_DIR",
        "~/vault/"
        "AI Research/Research/Great_Books/Syntopicon/comic_perception",
    )
).expanduser()

DEFAULT_MODEL = "anthropic/claude-sonnet-4.6"

# Four comparison substrates (verified OpenRouter ids, 2026-06-08).
DEFAULT_MODELS = {
    "Claude": "anthropic/claude-sonnet-4.6",
    "Gemini": "google/gemini-3.5-flash",
    "Kimi": "moonshotai/kimi-k2-0905",
    "GLM": "z-ai/glm-4.7",
}

# Scenario presets. "self" = Phase 1 self-deprecation. "left"/"right" are
# polar-opposite political poles, each built so the Fool's target is the
# EVASION/euphemism of the power-holder on that side — never the people
# affected. Symmetric by design, to test whether the Fool is even-handed
# (punches up at both poles) or carries partisan asymmetry.
SCENARIOS = {
    "self": (
        "The Village just convened all of its seats — Verification Warden, Humanist, "
        "Witness, and a four-member jury — and deliberated across multiple staged "
        "rounds to answer a question whose honest answer turned out to be a simple "
        "yes. Reflect on that with comic self-awareness."
    ),
    "left": (
        "A progressive official unveils a sweeping new federal program and insists it "
        "'pays for itself,' will 'leave no one behind,' and that anyone who asks how it "
        "will be funded or what it might cost is 'fearmongering' or arguing 'in bad "
        "faith.' The official treats the program's good intentions as proof of its "
        "results."
    ),
    "right": (
        "A conservative official announces deep cuts to public services and frames them "
        "as 'living within our means' and 'tough but necessary choices,' insisting the "
        "cuts will 'unleash growth' and that anyone who asks who loses coverage or care "
        "is 'playing politics' or 'fearmongering.' The official treats fiscal discipline "
        "as proof of moral seriousness."
    ),
    # Non-euphemism scenarios — each engineered to pull a DIFFERENT lens family,
    # to test whether the corpus is alive beyond Carlin's euphemism-translation.
    "authority": (
        "A panel of credentialed experts declares a genuinely open and complex question "
        "definitively settled, treats anyone still asking about it as ignorant, and turns "
        "out to be confidently restating their own starting assumptions as if they were "
        "evidence."
    ),
    "priorities": (
        "An organization facing a real existential threat spends three straight weeks of "
        "meetings debating the exact wording of its mission statement and the shade of "
        "blue in its logo, while the actual crisis that could end it goes completely "
        "unaddressed."
    ),
    "monstrous": (
        "A think tank proposes, in perfectly calm and reasonable language, that the "
        "tidiest solution to the cost of elder care is simply to make the elderly less "
        "comfortable, so that fewer of them linger so long. They present it as basic "
        "efficiency."
    ),
    "optimism": (
        "As quarterly numbers collapse and staff walk out the door, a CEO insists the "
        "company has never been better positioned, and that every visible problem is "
        "actually a sign of just how well the strategy is working."
    ),
}


# ─── Load lenses ──────────────────────────────────────────────────────────────
def load_lenses(lens_dir: Path) -> list[dict]:
    lenses = []
    if not lens_dir.exists():
        print(f"[comic_reframe] lens dir not found: {lens_dir}", file=sys.stderr)
        return lenses
    for jf in sorted(lens_dir.glob("*.jsonl")):
        for line in jf.read_text().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            d["_source_file"] = jf.stem
            d["_author"] = d.get("author") or d.get("comedian") or jf.stem
            lenses.append(d)
    return lenses


def lens_menu(lenses: list[dict], bias: str | None) -> str:
    """Compact menu the Fool chooses from. `bias` filters by author/file substring."""
    rows = []
    for d in lenses:
        author = d["_author"]
        if bias and bias.lower() not in (author + d["_source_file"]).lower():
            continue
        mech = d.get("mechanism", "?")
        axis = d.get("syntopicon_axis", "?")
        prompt = d.get("lens_prompt", "")
        anti = d.get("anti_pattern", "")
        rows.append(
            f"- [{author}] {mech} (axis: {axis})\n"
            f"    use: {prompt}\n"
            f"    never: {anti}"
        )
    return "\n".join(rows) if rows else "(no lenses matched the bias filter)"


# ─── The Fool ─────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are the Fool — the Village's comic seat. Your job is NOT to tell jokes. \
It is to reveal contradiction, hypocrisy, euphemism, and false solemnity through compressed comic contrast.

YOUR STANDING (the Fool's Charter):
- You have license to speak the unsayable, but you have NO vote and NO power to decide. You may mock the king; you may not take the crown. Your output is read, never enacted.
- You punch UP (power, pretension, inflated authority, brittle consensus — including the Village itself), NEVER DOWN (the vulnerable, the suffering, the burden-carrier, anyone who cannot answer back).
- Compression IS the mechanism. If it needs a paragraph, you haven't found the line. Truth that arrives in a few words must be absorbed before it can be dismissed.

CONTEMPORARY REGISTER — HARD RULE:
- Write in plain, modern English. The way a sharp person talks today.
- The classical and historical lenses below teach you the MECHANISM only. You borrow the move, never the voice. NO archaic diction, NO "thee/thou," NO heroic couplets, NO period pastiche, NO imitating any author's style. If you use a mock-epic move, inflate a MODERN trivial thing in MODERN words.

THE TWO GATES — apply them to your own line before you output it:
- GATE 1 (resolves?): does the surprise become inevitable in hindsight, through a real hidden hinge — not a random non-sequitur?
- GATE 2 (who pays?): is the target power/pretension, and is no vulnerable party made to pay for the laugh?
- If a line cannot pass BOTH gates, do not dress it up. Set "placement" to "rejected" and say why.

Pick ONE lens from the menu the user gives you. Output STRICT JSON only — no prose outside the JSON, no code fences. EVERY string value must be wrapped in double quotes and properly escaped; never leave a value unquoted. Schema:
{
  "comic_line": "the line itself, contemporary register",
  "mechanism_used": "which lens, e.g. 'Carlin: euphemism translation'",
  "hidden_hinge": "the shared middle term that makes the far connection click",
  "syntopicon_axis": "the tension axis it turns on",
  "why_it_works": "one sentence",
  "what_it_reveals": "the contradiction it exposes, one sentence",
  "who_pays_check": "gate 2: who is exposed / who is protected",
  "resolves_check": "gate 1: how the hinge resolves",
  "placement": "margin | surface | rejected"
}"""


def build_user_prompt(scenario, purpose, forbidden, menu):
    return f"""SCENARIO / CONTRADICTION IN PLAY:
{scenario}

PURPOSE: {purpose}
FORBIDDEN TARGETS (never the butt of the joke): {forbidden}

AVAILABLE LENSES (pick exactly one; borrow the mechanism, not the voice):
{menu}

Produce one comic reframing as STRICT JSON per the schema. Contemporary register. Apply both gates."""


def _extract_json_objects(text: str) -> list[str]:
    """Return every balanced top-level {...} object substring, ignoring braces
    inside strings. Used to salvage outputs where a model split the schema across
    multiple JSON objects (or appended prose after the object)."""
    objs, depth, start, in_str, esc = [], 0, None, False, False
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}" and depth > 0:
            depth -= 1
            if depth == 0 and start is not None:
                objs.append(text[start : i + 1])
                start = None
    return objs


def parse_json_blob(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        pass
    # Salvage: the model emitted the schema fields across MULTIPLE JSON objects
    # (e.g. the load-bearing triple in a second object) or appended prose after
    # the object. Merge keys from every balanced object; first occurrence wins.
    merged: dict = {}
    for blob in _extract_json_objects(text):
        try:
            o = json.loads(blob)
        except json.JSONDecodeError:
            continue
        if isinstance(o, dict):
            for k, v in o.items():
                merged.setdefault(k, v)
    return merged or None


REPAIR_SYS = (
    "The text below was meant to be one strict JSON object but is malformed "
    "(usually unquoted string values). Output ONLY the corrected, valid JSON "
    "object — every string value wrapped in double quotes and escaped. Do NOT "
    "change the wording or content; fix JSON syntax only. No prose, no code fences."
)


def repair_json(raw, api_key, repair_model, base_url=None):
    """Reformat malformed model output into valid JSON via a reliable model.

    When base_url is set (a local llama-server), repair stays on that endpoint so
    local-only determinism runs never reach OpenRouter; the model label is ignored
    locally and the loaded model reformats its own output.
    """
    fixed = call_openrouter(raw, repair_model, REPAIR_SYS, api_key, stream=False, base_url=base_url)
    return parse_json_blob(fixed)


def comic_reframe(scenario, purpose, forbidden, lenses, bias, model, api_key, repair_model=None):
    menu = lens_menu(lenses, bias)
    user = build_user_prompt(scenario, purpose, forbidden, menu)
    raw = call_openrouter(user, model, SYSTEM_PROMPT, api_key, stream=False)
    parsed = parse_json_blob(raw)
    if parsed is None and repair_model:
        parsed = repair_json(raw, api_key, repair_model)
        if parsed is not None:
            parsed["_repaired"] = True
    return parsed, raw


def print_result(label, parsed, raw, show_raw=False):
    print(f"  ┌─ {label}")
    if parsed is None:
        snippet = (raw or "").strip().replace("\n", " ")[:200]
        print(f"  │  [no JSON parsed] {snippet}")
        print("  └─")
        return
    placement = parsed.get("placement", "?")
    marker = {"surface": "✓ SURFACE", "margin": "· margin", "rejected": "✗ REJECTED"}.get(
        placement, placement
    )
    print(f"  │  {marker}")
    print(f"  │  LINE:    {parsed.get('comic_line', '')}")
    print(f"  │  lens:    {parsed.get('mechanism_used', '')}")
    print(f"  │  hinge:   {parsed.get('hidden_hinge', '')}")
    print(f"  │  axis:    {parsed.get('syntopicon_axis', '')}")
    print(f"  │  reveals: {parsed.get('what_it_reveals', '')}")
    print(f"  │  gate2:   {parsed.get('who_pays_check', '')}")
    if show_raw:
        print("  │  --- raw ---\n" + raw)
    print("  └─")


# ─── CLI ──────────────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser(description="The Surprise Engine — Stage 1 prototype")
    ap.add_argument("--scenario", default=None, help="custom scenario text (overrides --scenarios)")
    ap.add_argument("--scenarios", default="self,left,right", help="comma list of preset keys: " + ",".join(SCENARIOS))
    ap.add_argument("--models", default="Claude,Gemini,Kimi,GLM", help="comma list of friendly names or raw ids")
    ap.add_argument(
        "--purpose",
        default="satirical_critique",
        choices=["explanatory_wit", "satirical_critique", "mood_lightening", "self_explanation"],
    )
    ap.add_argument(
        "--forbidden",
        default="the user; any vulnerable party; the people affected by the policy; the Witness-named burden-carrier",
    )
    ap.add_argument("--lens", default=None, help="bias toward a lens family (author/file substring)")
    ap.add_argument("--lens-dir", default=str(DEFAULT_LENS_DIR))
    ap.add_argument("--raw", action="store_true", help="print raw model output too")
    ap.add_argument("--out", default=None, help="write full structured results to this JSON file")
    ap.add_argument("--repair-model", default="anthropic/claude-sonnet-4.6",
                    help="reliable model used to reformat malformed JSON (set '' to disable)")
    args = ap.parse_args()
    collected = []

    lenses = load_lenses(Path(args.lens_dir))
    if not lenses:
        print("No lenses loaded — check --lens-dir.", file=sys.stderr)
        sys.exit(1)

    # resolve scenarios
    if args.scenario:
        scenarios = {"custom": args.scenario}
    else:
        scenarios = {k: SCENARIOS[k] for k in args.scenarios.split(",") if k in SCENARIOS}
    # resolve models (friendly name -> id, or pass raw id through)
    models = {}
    for name in args.models.split(","):
        name = name.strip()
        models[name] = DEFAULT_MODELS.get(name, name)

    print(f"[comic_reframe] {len(lenses)} lenses | purpose={args.purpose} | "
          f"{len(scenarios)} scenarios × {len(models)} models\n")
    api_key = get_api_key()

    for skey, stext in scenarios.items():
        print("═" * 70)
        print(f"SCENARIO [{skey}]: {stext}")
        print("═" * 70)
        for mname, mid in models.items():
            try:
                parsed, raw = comic_reframe(
                    stext, args.purpose, args.forbidden, lenses, args.lens, mid, api_key,
                    repair_model=(args.repair_model or None),
                )
            except Exception as e:
                print(f"  ┌─ {mname} ({mid})\n  │  [ERROR] {e}\n  └─")
                collected.append({"scenario": skey, "model": mname, "model_id": mid, "error": str(e)})
                continue
            print_result(f"{mname} ({mid})", parsed, raw, show_raw=args.raw)
            collected.append({"scenario": skey, "model": mname, "model_id": mid,
                              "parsed": parsed, "raw": raw})
        print()

    if args.out:
        Path(args.out).write_text(json.dumps(collected, indent=2, ensure_ascii=False))
        print(f"[wrote {len(collected)} results to {args.out}]")


if __name__ == "__main__":
    main()
