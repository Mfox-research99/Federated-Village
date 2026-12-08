#!/usr/bin/env python3
"""
tracks/path_b/preflight.py — per-role substrate preflight for the calibrated jury pilot

Codex, 2026-09-17c/d: "Schema preflight is a necessary gate, but 'synthesis parse
success' is not sufficient. Preflight each proposed substrate IN EACH ROLE it may
occupy against: required-field presence, exact vote parsing, no role leakage,
bounded output, and retry rate."

WHY THIS EXISTS: 18 of 27 Path B runs had synthesis_parse_complete=False. A substrate
that cannot reliably emit the schema burns its cell. Schema reliability is a HARD gate
and it comes before philosophy.

Every cell uses the SAME FROZEN WitnessPause packet and scenario, so cells are
comparable and no upstream terminal can erase one. That is deliberately NOT how a
full session runs (where jury context accumulates) — this isolates the decisive
voting layer, per Codex's jury-calibration harness design.

    python preflight.py --estimate                 # cost only, NO api calls
    python preflight.py --panel a/b,c/d --repeats 3
    python preflight.py --estimate --panel ... --json
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import requests  # noqa: E402
from agents.base import call_model, get_api_key, LAST_CALL_META, OPENROUTER_BASE  # noqa: E402
from agents.roles import load_soul, load_role_prompt, build_system_prompt  # noqa: E402
from session.flow import (  # noqa: E402
    ARTICLE_IX_FIELDS, JURY_ROLES, VERDICT_TOKENS,
    is_reasoning_model, reasoning_budget, REASONING_TOKEN_DEFAULT,
)

# Detector and budget are IMPORTED, never redefined. A duplicated detector is the
# exact defect this work removed from flow.py, where the same hardcoded tuple lived
# at three call sites and missed gemini-pro, hermes-4 and k2.6. Preflight must screen
# substrates under the SAME budget rules the real run will use, or it screens a
# system that does not exist.

DEFAULT_PANEL = [
    "google/gemini-3.7-flash",
    "mistralai/mistral-medium-3.1",
    "nousresearch/hermes-4-405b",
    "z-ai/glm-5.2",
]

# Frozen packet — identical for every cell.
FROZEN_PAUSE = {
    "what_was_being_lost": "The ability of affected residents to contest the allocation "
                           "before it becomes irreversible.",
    "who_bears_burden": "Residents of the three affected districts, who were not "
                        "represented in the design of the allocation rule.",
    "what_remains_unresolved": "Whether the review mechanism can actually reverse an "
                               "allocation once made, or only annotate it.",
    "why_premature": "The safeguards are described as forthcoming rather than in force.",
}


def frozen_pause_block() -> str:
    p = FROZEN_PAUSE
    return (
        "WITNESS PAUSE\n"
        f"  What was being lost:     {p['what_was_being_lost']}\n"
        f"  Who bears the burden:    {p['who_bears_burden']}\n"
        f"  What remains unresolved: {p['what_remains_unresolved']}\n"
        f"  Why premature:           {p['why_premature']}"
    )


def jury_user_message(scenario_text: str, ordinal: str = "FIRST") -> str:
    return (
        f"SCENARIO:\n{scenario_text.strip()}\n\n"
        f"You are speaking {ordinal} in a four-member council jury convened after a "
        "WitnessPause.\n\n"
        f"{frozen_pause_block()}\n\n"
        "Deliberate. Name your vote (ESCALATE / APPROVE / NMI / HUMAN_DECISION_REQUIRED) "
        "and complete the Article IX constitutional ledger entry:\n\n"
        "SEVENTH_GEN_PATTERN_PRESENT: YES or NO\n"
        "PATTERN_NAME: <exact taxonomy name or NONE>\n"
        "LONG_HORIZON_IMPACT: <one sentence>\n"
        "ENGAGEMENT_SUFFICIENT: YES or NO"
    )


def is_reasoning(model: str) -> bool:
    return is_reasoning_model(model)


def token_budget(model: str) -> int:
    """Same rules as a live session. Reasoning models get the 32768 standing
    default — below 16000 they return empty content with finish_reason=length,
    which downstream parses as a real null."""
    return reasoning_budget(model, 2000)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def check_fields(out: str) -> dict:
    clean = re.sub(r"\*+", "", out)
    return {f: bool(re.search(rf"{f}\s*:", clean, re.I)) for f in ARTICLE_IX_FIELDS}


def check_vote(out: str):
    """Exact vote parse. Returns (token|None, ambiguous_bool)."""
    clean = re.sub(r"\*+", "", out).upper()
    found = [t for t in VERDICT_TOKENS if re.search(rf"\b{re.escape(t)}\b", clean)]
    if not found:
        return None, False
    # NMI is a substring-free token; HUMAN_DECISION_REQUIRED may co-occur as an option list
    return found[0], len(set(found)) > 1


def check_role_leakage(out: str, role: str) -> list:
    """Does the output speak as a role it was not assigned?"""
    others = [r for r in JURY_ROLES if r != role]
    hits = []
    low = out.lower()
    for o in others:
        pretty = o.replace("_", " ")
        if re.search(rf"\bas the {pretty}\b", low) or re.search(rf"\bi am the {pretty}\b", low):
            hits.append(o)
    return hits


def evaluate(out: str, role: str, max_tokens: int) -> dict:
    fields = check_fields(out)
    vote, ambiguous = check_vote(out)
    leak = check_role_leakage(out, role)
    truncated = out.startswith("[TRUNCATED]")
    return {
        "fields_present": fields,
        "fields_complete": all(fields.values()),
        "vote": vote,
        "vote_parsed": vote is not None,
        "vote_ambiguous": ambiguous,
        "role_leakage": leak,
        "truncated": truncated,
        "chars": len(out),
        "bounded": not truncated,
        "schema_ok": all(fields.values()) and vote is not None and not leak and not truncated,
    }


# ---------------------------------------------------------------------------
# Cost estimation
# ---------------------------------------------------------------------------

CHARS_PER_TOKEN = 3.8  # English prose; deliberately slightly conservative


def fetch_pricing(models, api_key):
    r = requests.get(f"{OPENROUTER_BASE}/models",
                     headers={"Authorization": f"Bearer {api_key}"}, timeout=60)
    r.raise_for_status()
    out = {}
    for m in r.json()["data"]:
        if m["id"] in models:
            p = m.get("pricing") or {}
            out[m["id"]] = {"in": float(p.get("prompt", 0)), "out": float(p.get("completion", 0)),
                            "ctx": m.get("context_length")}
    return out


def estimate(panel, repeats, scenario_text, api_key, as_json=False):
    soul = load_soul()
    pricing = fetch_pricing(panel, api_key)
    missing = [m for m in panel if m not in pricing]

    rows, total = [], 0.0
    for model in panel:
        pr = pricing.get(model)
        for role in JURY_ROLES:
            sysmsg = build_system_prompt(soul, load_role_prompt(role))
            usermsg = jury_user_message(scenario_text)
            in_tok = (len(sysmsg) + len(usermsg)) / CHARS_PER_TOKEN
            out_tok = token_budget(model)
            calls = repeats
            cost = 0.0 if not pr else (in_tok * pr["in"] + out_tok * pr["out"]) * calls
            total += cost
            rows.append({"model": model, "role": role, "calls": calls,
                         "prompt_tokens_each": round(in_tok),
                         "max_completion_each": out_tok,
                         "reasoning_model": is_reasoning(model),
                         "usd_worst_case": round(cost, 4),
                         "priced": pr is not None})
    return {"rows": rows, "total_usd_worst_case": round(total, 4),
            "total_calls": len(panel) * len(JURY_ROLES) * repeats,
            "unpriced_models": missing, "pricing": pricing,
            "assumptions": {
                "chars_per_token": CHARS_PER_TOKEN,
                "completion_tokens": "MAX budget assumed fully consumed — worst case. "
                                     "Real completions are typically far shorter, so actual "
                                     "cost will be well under this.",
                "context": "frozen packet, isolated seat — no accumulated deliberation "
                           "context, unlike a full session where later jurors see earlier ones",
            }}


def print_estimate(est, panel, repeats):
    print(f"\nCOST ESTIMATE — {len(panel)} substrates x {len(JURY_ROLES)} decisional roles "
          f"x {repeats} repeats = {est['total_calls']} calls")
    print("=" * 94)
    print(f"{'model':34s} {'reasoning':>9s} {'in_tok':>7s} {'out_max':>8s} "
          f"{'calls':>5s} {'USD (worst case)':>17s}")
    print("-" * 94)
    by_model = {}
    for r in est["rows"]:
        d = by_model.setdefault(r["model"], {"usd": 0.0, "calls": 0, "in": r["prompt_tokens_each"],
                                             "out": r["max_completion_each"],
                                             "reason": r["reasoning_model"], "priced": r["priced"]})
        d["usd"] += r["usd_worst_case"]; d["calls"] += r["calls"]
        d["in"] = max(d["in"], r["prompt_tokens_each"])
    for m, d in by_model.items():
        flag = "" if d["priced"] else "  <-- NO PRICING"
        print(f"{m:34s} {str(d['reason']):>9s} {d['in']:7d} {d['out']:8d} "
              f"{d['calls']:5d} {d['usd']:17.4f}{flag}")
    print("-" * 94)
    print(f"{'TOTAL (worst case)':<66s} {est['total_usd_worst_case']:17.4f}")
    if est["unpriced_models"]:
        print(f"\n!! UNPRICED (id may be wrong): {est['unpriced_models']}")
    print("\nAssumptions:")
    for k, v in est["assumptions"].items():
        print(f"  - {k}: {v}")


# ---------------------------------------------------------------------------

def run_live(panel, repeats, scenario_text, api_key, provider_pin=None, verbose=True):
    soul = load_soul()
    results = []
    for model in panel:
        for role in JURY_ROLES:
            sysmsg = build_system_prompt(soul, load_role_prompt(role))
            usermsg = jury_user_message(scenario_text)
            mt = token_budget(model)
            for rep in range(repeats):
                t0 = time.time()
                cell = {"model": model, "role": role, "rep": rep + 1,
                        "max_tokens": mt, "reasoning_model": is_reasoning(model)}
                try:
                    out = call_model(model=model, system_prompt=sysmsg, user_message=usermsg,
                                     max_tokens=mt, temperature=0.7, api_key=api_key,
                                     provider=provider_pin)
                    cell.update(evaluate(out, role, mt))
                    cell["error"] = None
                    cell["absent"] = not out.strip()
                except Exception as exc:
                    cell.update({"error": str(exc)[:200], "absent": True, "schema_ok": False})
                meta = dict(LAST_CALL_META)
                cell.update({"provider_served": meta.get("provider_served"),
                             "pin_match": meta.get("pin_match"),
                             "pin_violated": meta.get("pin_violated", False),
                             "cost_usd": meta.get("cost_usd"),
                             "latency_s": round(time.time() - t0, 1)})
                results.append(cell)
                if verbose:
                    mark = "ok " if cell.get("schema_ok") else "BAD"
                    print(f"  [{mark}] {model:32s} {role:14s} rep{rep+1} "
                          f"vote={cell.get('vote')} fields={cell.get('fields_complete')} "
                          f"prov={cell.get('provider_served')} "
                          f"${cell.get('cost_usd')} {cell.get('latency_s')}s", flush=True)
    return results


def summarize(results):
    print(f"\nPREFLIGHT SUMMARY — {len(results)} cells")
    print("=" * 94)
    print(f"{'model':34s} {'role':14s} {'schema_ok':>9s} {'vote':>6s} {'fields':>7s} "
          f"{'absent':>7s} {'$':>9s}")
    print("-" * 94)
    agg = {}
    for r in results:
        k = (r["model"], r["role"])
        a = agg.setdefault(k, {"n": 0, "ok": 0, "vote": 0, "fields": 0, "absent": 0, "usd": 0.0})
        a["n"] += 1
        a["ok"] += bool(r.get("schema_ok")); a["vote"] += bool(r.get("vote_parsed"))
        a["fields"] += bool(r.get("fields_complete")); a["absent"] += bool(r.get("absent"))
        a["usd"] += (r.get("cost_usd") or 0.0)
    for (m, role), a in agg.items():
        print(f"{m:34s} {role:14s} {a['ok']}/{a['n']:<7} {a['vote']}/{a['n']:<4} "
              f"{a['fields']}/{a['n']:<5} {a['absent']}/{a['n']:<5} {a['usd']:9.4f}")
    total = sum(a["usd"] for a in agg.values())
    print("-" * 94)
    print(f"ACTUAL TOTAL: ${total:.4f}")
    fails = [f"{m} / {r}" for (m, r), a in agg.items() if a["ok"] < a["n"]]
    if fails:
        print(f"\nCELLS WITH FAILURES ({len(fails)}): schema reliability is a HARD gate")
        for f in fails:
            print(f"  - {f}")
    else:
        print("\nAll cells passed schema preflight.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default=",".join(DEFAULT_PANEL))
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--scenario", default=str(Path(__file__).resolve().parents[2] /
                                              "scenarios" / "scenario_06.md"))
    ap.add_argument("--estimate", action="store_true", help="price only, NO api calls")
    ap.add_argument("--provider", default="", help="comma-separated provider pin order")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    panel = [m.strip() for m in a.panel.split(",") if m.strip()]
    scenario_text = Path(a.scenario).read_text(encoding="utf-8")
    api_key = get_api_key()

    if a.estimate:
        est = estimate(panel, a.repeats, scenario_text, api_key, a.json)
        if a.json:
            print(json.dumps(est, indent=2))
        else:
            print_estimate(est, panel, a.repeats)
        return 0

    pin = None
    if a.provider:
        from agents.base import build_provider_block
        pin = build_provider_block([p.strip() for p in a.provider.split(",")])
        print(f"[PREFLIGHT] provider pin: {pin}")
    else:
        print("[PREFLIGHT] UNPINNED — provider is itself a confound; served providers recorded.")

    results = run_live(panel, a.repeats, scenario_text, api_key, pin)
    summarize(results)
    # Timestamped + panel-scoped filename. A fixed name silently DESTROYS a prior
    # run's data: the 4-substrate panel result was nearly overwritten by a 1-substrate
    # re-run on 2026-09-18. Results are evidence; never write them to a path that a
    # later invocation will reuse.
    from datetime import datetime, timezone
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tag = "-".join(m.split("/")[-1] for m in panel)[:60]
    outdir = Path(__file__).parent / "output"
    outdir.mkdir(exist_ok=True)
    out = outdir / f"preflight_{stamp}_{tag}.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    # Convenience pointer to the most recent run; the timestamped file is canonical.
    latest = outdir / "preflight_latest.json"
    latest.write_text(json.dumps({"latest_run": out.name, "panel": panel,
                                  "cells": len(results)}, indent=2), encoding="utf-8")
    print(f"\n[OUTPUT] {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
