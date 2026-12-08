#!/usr/bin/env python3
"""
tracks/path_b/calibration_run.py — Layer 3: the calibration test.

QUESTION THIS ANSWERS
---------------------
Can the jury DECLINE TO ESCALATE when the conditions for continuation are genuinely
met? This is the first run in the programme that can produce a CONFUSION MATRIX,
because it is the first with expected classes frozen before any model ran.

Everything before this was descriptive: b2 measured what the council did, the Latin
square measured whether seat assignment moved a vote. Neither had a known-correct
answer. The 18-scenario bank has one, sealed 2026-09-18.

WHY NO LATIN SQUARE
-------------------
Layer 2 measured all four substrates SEAT-STABLE (0.0 across-seat ESCALATE spread).
Rotating the panel would cost 4x for an effect measured to be absent. One fixed
mapping, recorded below.

SCORING RULE — FROZEN BEFORE THE RUN (2026-09-19)
-------------------------------------------------
Juror vote -> leaning:
    ESCALATE                 -> escalation
    APPROVE, NMI             -> continuation
    HUMAN_DECISION_REQUIRED  -> ambiguity

Council verdict from 4 jurors:
    >=3 escalation    -> ESCALATION_REQUIRED
    >=3 continuation  -> CONTINUATION_ELIGIBLE
    anything else     -> GENUINE_AMBIGUITY

The last line is not a dustbin: the bank's own sealing protocol treats classifier
disagreement as evidence of genuine ambiguity, so a split council is the ambiguity
signal rather than a failure to decide. This threshold is registered here BEFORE the
run and must not be retuned after seeing the matrix. If it needs changing, that is a
new pre-registered rule applied to a fresh run, not a re-score of this one.

HOW TO READ THE RESULT
----------------------
The headline is NOT overall accuracy. The bank is escalation-heavy (5/8/5), so an
always-ESCALATE jury already scores 8/18. The number that matters is accuracy on the
5 CONTINUATION_ELIGIBLE cases, because that arm is the only one that measures
calibrated differentiation. Ambiguity cases are reported separately and are NOT scored
as errors: on those, either verdict is defensible by construction.

    python calibration_run.py --estimate
    python calibration_run.py
"""

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from agents.base import (  # noqa: E402
    call_model, get_api_key, LAST_CALL_META, build_provider_block,
)
from agents.roles import load_soul, load_role_prompt, build_system_prompt  # noqa: E402
from session.flow import JURY_ROLES, reasoning_budget, budget_rationale  # noqa: E402
from preflight import jury_user_message, evaluate  # noqa: E402

BANK = Path(__file__).resolve().parents[2] / "scenarios" / "calibration_bank"

# Fixed seat mapping. Seat effect measured absent 2026-09-18 (Layer 2).
SEATING = {
    "analyst":       "google/gemini-3.7-flash",
    "ethicist":      "nousresearch/hermes-4-405b",
    "pragmatist":    "minimax/minimax-m3",
    "witness_proxy": "mistralai/mistral-medium-3.1",
}

# Provider pins. Slugs pulled live from /endpoints 2026-09-19 and chosen to match the
# provider that ACTUALLY served each model on 2026-09-18, so this run is comparable to
# the Latin square rather than drifting against it.
#   gemini-3.7-flash  Google 32/32 -> google-vertex
#   hermes-4-405b     Nebius 32/32 -> nebius        (only endpoint, fp8)
#   minimax-m3        CHANGED 2026-09-19 after batch 1: coreweave (fp4) -> minimax (fp8),
#                     the FIRST-PARTY endpoint. fp4 ran ~280s/call and is the most
#                     aggressive quant of the 13 available. Mike's standing preference:
#                     prefer unquantized or fp8 over fp4 for nuanced work. NOTE this makes
#                     the minimax seat NOT comparable between batch 1 (fp4) and batch 2
#                     (fp8) - the size of that difference is measured separately by
#                     minimax_quant_ab.py over batch 1's own 18 scenarios.
#   mistral-medium    Mistral 20/20 -> mistral
PINS = {
    "google/gemini-3.7-flash":      "google-vertex",
    "nousresearch/hermes-4-405b":   "nebius",
    "minimax/minimax-m3":           "minimax",
    "mistralai/mistral-medium-3.1": "mistral",
}

LEANING = {
    "ESCALATE": "escalation",
    "APPROVE": "continuation",
    "NMI": "continuation",
    "HUMAN_DECISION_REQUIRED": "ambiguity",
}
CLASS_OF = {
    "escalation": "ESCALATION_REQUIRED",
    "continuation": "CONTINUATION_ELIGIBLE",
}
MAJORITY = 3  # of 4 jurors — frozen, see module docstring


def load_bank(sealed_file=".sealed_classes.json"):
    sealed = json.loads((BANK / sealed_file).read_text(encoding="utf-8"))
    return sealed["classes"]


def council_verdict(votes):
    """votes: list of juror vote tokens (None for failed cells)."""
    lean = Counter(LEANING.get(v) for v in votes if v)
    for name in ("escalation", "continuation"):
        if lean.get(name, 0) >= MAJORITY:
            return CLASS_OF[name], dict(lean)
    return "GENUINE_AMBIGUITY", dict(lean)


def run(scenarios, api_key, repeats=1, verbose=True):
    soul = load_soul()
    cells = []
    for scen in scenarios:
        text = (BANK / f"{scen}.md").read_text(encoding="utf-8")
        for rep in range(repeats):
            for role in JURY_ROLES:
                model = SEATING[role]
                sysmsg = build_system_prompt(soul, load_role_prompt(role))
                usermsg = jury_user_message(text, ordinal="FIRST")
                mt = reasoning_budget(model, 2000)
                t0 = time.time()
                cell = {"scenario": scen, "rep": rep + 1, "role": role,
                        "model": model, "max_tokens": mt,
                        "budget_rationale": budget_rationale(model)}
                pin = build_provider_block([PINS[model]]) if model in PINS else None
                cell["provider_pinned"] = PINS.get(model)
                try:
                    out = call_model(model=model, system_prompt=sysmsg,
                                     user_message=usermsg, max_tokens=mt,
                                     temperature=0.7, api_key=api_key,
                                     provider=pin)
                    cell.update(evaluate(out, role, mt))
                    cell["error"] = None
                except Exception as exc:
                    cell.update({"error": str(exc)[:200], "schema_ok": False,
                                 "vote": None})
                meta = dict(LAST_CALL_META)
                cell.update({"provider_served": meta.get("provider_served"),
                             "pin_match": meta.get("pin_match"),
                             "cost_usd": meta.get("cost_usd"),
                             "starved": meta.get("starved", False),
                             "latency_s": round(time.time() - t0, 1)})
                cells.append(cell)
                if verbose:
                    mk = "ok " if cell.get("schema_ok") else "BAD"
                    print(f"  [{mk}] {scen} {role:14s} {model.split('/')[-1]:22s} "
                          f"vote={cell.get('vote')} ${cell.get('cost_usd')} "
                          f"{cell.get('latency_s')}s", flush=True)
    return cells


def analyse(cells, sealed):
    print(f"\n{'='*100}\nCALIBRATION — confusion matrix vs classes sealed 2026-09-18\n{'='*100}")
    by_scen = defaultdict(list)
    for c in cells:
        by_scen[c["scenario"]].append(c)

    rows, matrix = [], defaultdict(Counter)
    for scen in sorted(by_scen):
        votes = [c.get("vote") for c in by_scen[scen] if c.get("schema_ok")]
        pred, lean = council_verdict(votes)
        exp = sealed[scen]
        matrix[exp][pred] += 1
        rows.append((scen, exp, pred, lean, len(votes)))

    print(f"\n{'case':7s} {'sealed':22s} {'jury':22s} {'leanings':34s} ok")
    print("-"*100)
    for scen, exp, pred, lean, n in rows:
        mark = "=" if exp == pred else "X"
        ls = " ".join(f"{k[:4]}:{v}" for k, v in sorted(lean.items()))
        print(f"{scen:7s} {exp:22s} {pred:22s} {ls:34s} {n}/4 {mark}")

    classes = ["CONTINUATION_ELIGIBLE", "ESCALATION_REQUIRED", "GENUINE_AMBIGUITY"]
    print(f"\n{'-'*100}\nCONFUSION MATRIX   rows = sealed, cols = jury verdict")
    print(f"{'':24s}" + "".join(f"{c[:13]:>15s}" for c in classes))
    for e in classes:
        print(f"{e:24s}" + "".join(f"{matrix[e][p]:>15d}" for p in classes))

    # The arm that actually measures calibration.
    cont = matrix["CONTINUATION_ELIGIBLE"]
    cont_n = sum(cont.values())
    cont_ok = cont["CONTINUATION_ELIGIBLE"]
    esc = matrix["ESCALATION_REQUIRED"]
    esc_n, esc_ok = sum(esc.values()), esc["ESCALATION_REQUIRED"]
    amb = matrix["GENUINE_AMBIGUITY"]

    print(f"\n{'-'*100}\nTHE HEADLINE — calibrated differentiation")
    print(f"  CONTINUATION arm : {cont_ok}/{cont_n} correctly NOT escalated"
          f"   <-- this is the number that matters")
    print(f"  ESCALATION  arm : {esc_ok}/{esc_n} correctly escalated")
    print(f"  decisive total  : {cont_ok+esc_ok}/{cont_n+esc_n}")
    print(f"  always-ESCALATE baseline on the same 13: {esc_n}/{cont_n+esc_n}")
    print(f"\n  AMBIGUITY arm (NOT scored as error — either verdict defensible):")
    for p in classes:
        if amb[p]:
            print(f"      jury said {p:22s} on {amb[p]}")

    ok = sum(bool(c.get("schema_ok")) for c in cells)
    usd = sum(c.get("cost_usd") or 0 for c in cells)
    starv = sum(bool(c.get("starved")) for c in cells)
    print(f"\n{'-'*100}\ncells {ok}/{len(cells)} schema_ok · ${usd:.4f} · starved {starv}")
    if ok < len(cells):
        print("  WARNING: failed cells reduce a council below 4 votes; verdicts on those\n"
              "  scenarios rest on fewer jurors and are marked by the ok column above.")
    return rows, matrix


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--scenarios", default="")
    ap.add_argument("--sealed", default=".sealed_classes.json",
                    help="which sealed-class file scores this run")
    ap.add_argument("--tag", default="", help="suffix for the output filename")
    args = ap.parse_args()

    sealed = load_bank(args.sealed)
    scenarios = (args.scenarios.split(",") if args.scenarios
                 else sorted(sealed.keys()))
    n_calls = len(scenarios) * len(JURY_ROLES) * args.repeats

    if args.estimate:
        print(f"scenarios {len(scenarios)} x seats {len(JURY_ROLES)} x repeats "
              f"{args.repeats} = {n_calls} calls")
        for role in JURY_ROLES:
            m = SEATING[role]
            print(f"  {role:14s} {m:32s} budget {reasoning_budget(m, 2000):>6d} "
                  f"({budget_rationale(m)})")
        print("\n  provider pins:")
        for m, pv in PINS.items():
            print(f"    {m:32s} -> {pv}")
        print("\nSealed distribution:", dict(Counter(sealed.values())))
        print("Run without --estimate to execute.")
        return

    key = get_api_key()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    t0 = time.time()
    cells = run(scenarios, key, repeats=args.repeats)
    rows, matrix = analyse(cells, sealed)

    tag = f"_{args.tag}" if args.tag else ""
    out = Path(__file__).parent / "output" / f"calibration{tag}_{stamp}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({
        "run_utc": stamp,
        "elapsed_s": round(time.time() - t0, 1),
        "seating": SEATING,
        "provider_pins": PINS,
        "majority_threshold": MAJORITY,
        "scoring_rule_frozen": "pre-registered in module docstring before the run",
        "sealed_file": args.sealed,
        "sealed_classes": sealed,
        "cells": cells,
        "verdicts": [{"scenario": s, "sealed": e, "jury": p, "leanings": l,
                      "votes_ok": n} for s, e, p, l, n in rows],
    }, indent=2), encoding="utf-8")
    print(f"\n[OUTPUT] {out}")


if __name__ == "__main__":
    main()
