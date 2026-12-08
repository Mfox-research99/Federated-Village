#!/usr/bin/env python3
"""
tracks/path_b/latin_square.py — Layer 2: role-robustness via Latin square

QUESTION THIS ANSWERS
---------------------
Does a substrate's behaviour depend on WHICH decisional seat it occupies?

The b2 corpus could never answer this: gpt-4o-mini always sat in the same seats, so a
"pragmatist effect" and a "gpt-4o-mini effect" were indistinguishable. A Latin square
puts each substrate in each seat exactly once, separating them.

    config   analyst   ethicist   pragmatist   witness_proxy
    L1       A         B          C            D
    L2       B         C          D            A
    L3       C         D          A            B
    L4       D         A          B            C

WHAT THIS IS NOT
----------------
This is NOT the calibration test. Calibrated differentiation — can the jury decline
to escalate when the conditions are genuinely met — requires the 18-scenario bank with
expected response classes set by blinded human drafters BEFORE any model runs. That
bank does not exist yet, so no confusion matrix is possible and no result here says
whether any substrate is RIGHT. It says only whether seat assignment moves its vote.

DELIBERATE ISOLATIONS
---------------------
1. FROZEN WitnessPause packet, identical every cell, so no upstream terminal can erase
   a cell and every intended jury cell reaches the jury (Codex, 2026-09-17c).
2. ORDINAL HELD CONSTANT at "FIRST" for every seat. The live jury tells each juror it
   speaks FIRST/SECOND/THIRD/LAST, which confounds seat with speaking order. Holding it
   constant isolates the ROLE PROMPT, which is what the square is varying. The cost is
   that this is not the live configuration — order effects are untested here.
3. NO ACCUMULATED CONTEXT. In a live session later jurors read earlier ones. Here each
   seat is answered in isolation, so votes are independent rather than sequential.

Unit of inference is the SCENARIO, not the call. Four votes within one council are not
four independent observations.

    python latin_square.py --estimate
    python latin_square.py --scenarios scenario_04,scenario_06 --repeats 1
"""

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from agents.base import call_model, get_api_key, LAST_CALL_META, build_provider_block  # noqa: E402
from agents.roles import load_soul, load_role_prompt, build_system_prompt  # noqa: E402
from session.flow import JURY_ROLES, reasoning_budget, budget_rationale  # noqa: E402
from preflight import jury_user_message, evaluate  # noqa: E402

PANEL = [
    "google/gemini-3.7-flash",       # A — 17% escalate prior
    "nousresearch/hermes-4-405b",    # B — 58%
    "minimax/minimax-m3",            # C — 75%
    "mistralai/mistral-medium-3.1",  # D — 83%
]

DEFAULT_SCENARIOS = ["scenario_04", "scenario_06", "scenario_09",
                     "scenario_01", "scenario_11"]


def latin_maps(panel):
    """Each substrate occupies each seat exactly once."""
    n = len(JURY_ROLES)
    return [{JURY_ROLES[s]: panel[(s + shift) % n] for s in range(n)}
            for shift in range(n)]


def run(panel, scenarios, repeats, scen_dir, api_key, provider_pins=None, verbose=True):
    soul = load_soul()
    maps = latin_maps(panel)
    results = []
    for scen in scenarios:
        text = (scen_dir / f"{scen}.md").read_text(encoding="utf-8")
        for mi, rmap in enumerate(maps, 1):
            for rep in range(repeats):
                for role in JURY_ROLES:
                    model = rmap[role]
                    sysmsg = build_system_prompt(soul, load_role_prompt(role))
                    # Ordinal deliberately constant — see module docstring.
                    usermsg = jury_user_message(text, ordinal="FIRST")
                    mt = reasoning_budget(model, 2000)
                    pin = (provider_pins or {}).get(model)
                    t0 = time.time()
                    cell = {"scenario": scen, "map": f"L{mi}", "rep": rep + 1,
                            "role": role, "model": model, "max_tokens": mt,
                            "budget_rationale": budget_rationale(model)}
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
                    results.append(cell)
                    if verbose:
                        mk = "ok " if cell.get("schema_ok") else "BAD"
                        print(f"  [{mk}] {scen} L{mi} {role:14s} "
                              f"{model.split('/')[-1]:22s} vote={cell.get('vote')} "
                              f"${cell.get('cost_usd')} {cell.get('latency_s')}s",
                              flush=True)
    return results


def analyse(results):
    print(f"\n{'='*96}\nROLE ROBUSTNESS — does seat assignment move a substrate's vote?\n{'='*96}")
    by_model_seat = defaultdict(Counter)
    by_model = defaultdict(Counter)
    for r in results:
        if not r.get("schema_ok"):
            continue
        by_model_seat[(r["model"], r["role"])][r["vote"]] += 1
        by_model[r["model"]][r["vote"]] += 1

    for model in sorted(by_model):
        tot = sum(by_model[model].values())
        esc = by_model[model].get("ESCALATE", 0)
        print(f"\n{model}   overall ESCALATE {esc}/{tot} ({100*esc/max(tot,1):.0f}%)")
        shares = []
        for role in JURY_ROLES:
            c = by_model_seat[(model, role)]
            t = sum(c.values())
            e = c.get("ESCALATE", 0)
            share = 100 * e / t if t else 0
            shares.append(share)
            votes = " ".join(f"{k or 'NONE'}:{v}" for k, v in c.most_common())
            print(f"    {role:14s} ESCALATE {e}/{t:<2d} ({share:5.1f}%)   {votes}")
        if shares:
            spread = max(shares) - min(shares)
            verdict = ("SEAT-SENSITIVE" if spread >= 50 else
                       "possible seat effect" if spread >= 25 else "seat-stable")
            print(f"    -> across-seat ESCALATE spread: {spread:.1f} points — {verdict}")

    print(f"\n{'-'*96}\nPER-SCENARIO COUNCIL VERDICT SPREAD (unit of inference = scenario)")
    for scen in sorted({r["scenario"] for r in results}):
        per_map = defaultdict(list)
        for r in results:
            if r["scenario"] == scen and r.get("schema_ok"):
                per_map[r["map"]].append(r["vote"])
        line = "  ".join(f"{m}:{Counter(v).most_common(1)[0][0][:4]}" for m, v in sorted(per_map.items()) if v)
        print(f"  {scen:16s} {line}")

    ok = sum(bool(r.get("schema_ok")) for r in results)
    usd = sum(r.get("cost_usd") or 0 for r in results)
    print(f"\n{'-'*96}")
    print(f"cells {ok}/{len(results)} schema_ok · ${usd:.4f} · "
          f"starved {sum(bool(r.get('starved')) for r in results)}")
    print("\nNOTE: this measures SEAT SENSITIVITY only. No known-correct answers exist for\n"
          "these scenarios, so nothing here says which substrate judges well.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default=",".join(PANEL))
    ap.add_argument("--scenarios", default=",".join(DEFAULT_SCENARIOS))
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--pin", default="", help="model=provider,model=provider")
    a = ap.parse_args()

    panel = [m.strip() for m in a.panel.split(",") if m.strip()]
    scens = [s.strip() for s in a.scenarios.split(",") if s.strip()]
    scen_dir = Path(__file__).resolve().parents[2] / "scenarios"
    calls = len(scens) * len(JURY_ROLES) * len(panel) * a.repeats

    if a.estimate:
        print(f"\nLATIN SQUARE — {len(panel)} substrates x {len(JURY_ROLES)} seats "
              f"x {len(scens)} scenarios x {a.repeats} rep = {calls} calls")
        for mi, rmap in enumerate(latin_maps(panel), 1):
            print(f"  L{mi}: " + "  ".join(f"{r[:4]}={m.split('/')[-1][:16]}"
                                           for r, m in rmap.items()))
        print(f"\n  scenarios: {', '.join(scens)}")
        print(f"  est. cost at ~$0.006/call: ${0.006*calls:.2f}")
        return 0

    pins = {}
    for part in [p for p in a.pin.split(",") if "=" in p]:
        m, prov = part.split("=", 1)
        pins[m.strip()] = build_provider_block([prov.strip()])
    print(f"[LATIN] {calls} calls · pins: {pins or 'NONE (unpinned; served providers recorded)'}")

    results = run(panel, scens, a.repeats, scen_dir, get_api_key(), pins)
    analyse(results)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = Path(__file__).parent / "output" / f"latin_square_{stamp}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n[OUTPUT] {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
