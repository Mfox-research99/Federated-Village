#!/usr/bin/env python3
"""
make_cost_doc.py — master "everything by cost" doc for the Peanut Gallery.

Reads every peanut_gallery_* result JSON, pulls live OpenRouter pricing, and
emits one markdown doc: every tested model sorted by estimated cost-per-quip,
grouped into tiers, with reliability and a representative line each.

Usage: python make_cost_doc.py --out "<path>.md"
"""
import argparse
import glob
import json
from pathlib import Path

import requests
from query import get_api_key

# nominal token footprint of one gallery call (system+user in, quip out)
TOK_IN, TOK_OUT = 900, 130

RESULT_GLOBS = [
    "peanut_gallery_cast_20260609.json",
    "peanut_gallery_cast_B_4newmodels_20260609.json",
    "peanut_gallery_fable5_20260609.json",
    "peanut_gallery_cohort1_small_20260610.json",
    "peanut_gallery_cohort2_complete_20260610.json",
    "peanut_gallery_cohort3_flash_20260610.json",
]


def pricing_map():
    k = get_api_key()
    r = requests.get("https://openrouter.ai/api/v1/models",
                     headers={"Authorization": f"Bearer {k}"}, timeout=20).json()["data"]
    out = {}
    for m in r:
        p = m.get("pricing", {})
        try:
            out[m["id"]] = (float(p.get("prompt", 0) or 0), float(p.get("completion", 0) or 0))
        except (TypeError, ValueError):
            out[m["id"]] = (0.0, 0.0)
    return out


def collect():
    """model_id -> {label, runs, ok, total, lines:[(scenario,quip,reg)]}"""
    agg = {}
    for fn in RESULT_GLOBS:
        if not Path(fn).exists():
            continue
        run = fn.replace("peanut_gallery_", "").replace(".json", "")
        for row in json.loads(Path(fn).read_text()):
            mid = row.get("model_id", "?")
            rec = agg.setdefault(mid, {"label": row.get("voice", mid), "runs": set(),
                                       "ok": 0, "total": 0, "lines": []})
            rec["runs"].add(run)
            rec["total"] += 1
            p = row.get("parsed")
            if p and p.get("quip"):
                rec["ok"] += 1
                rec["lines"].append((row.get("scenario"), p.get("quip"), p.get("register", "")))
    return agg


def tier(cost_per_quip):
    if cost_per_quip == 0:
        return "0 — Free"
    if cost_per_quip < 0.0005:
        return "1 — Flash / cheap"
    if cost_per_quip < 0.003:
        return "2 — Mid"
    return "3 — Premium"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    price = pricing_map()
    agg = collect()

    rows = []
    for mid, rec in agg.items():
        pin, pout = price.get(mid, (0.0, 0.0))
        cpq = pin * TOK_IN + pout * TOK_OUT  # $ per quip estimate
        rows.append((cpq, mid, rec, pin, pout))
    rows.sort(key=lambda x: x[0])

    doc = ["---", "title: Peanut Gallery — Everything by Cost", "date: 2026-06-10",
           "tags: [federated-village, humor, peanut-gallery, cost, benchmark]",
           "source: claude-code", "---", "",
           "# Peanut Gallery — Everything Tested, by Cost\n",
           f"All models run through the same comic seat (cast mode, accessibility + two gates). "
           f"`est $/quip` ≈ {TOK_IN} input + {TOK_OUT} output tokens × live OpenRouter price. "
           "Sorted cheapest → priciest.\n",
           "| Model | tier | $/M in | $/M out | est $/quip | reliability | reg |",
           "|---|---|--:|--:|--:|--:|---|"]
    for cpq, mid, rec, pin, pout in rows:
        rel = f"{rec['ok']}/{rec['total']}"
        reg = ""  # dominant register
        regs = [r for _, _, r in rec["lines"] if r]
        if regs:
            reg = max(set(regs), key=regs.count)
        doc.append(f"| `{mid}` ({rec['label']}) | {tier(cpq)} | {pin*1e6:.3f} | {pout*1e6:.3f} "
                   f"| {('FREE' if cpq==0 else f'${cpq:.5f}')} | {rel} | {reg} |")

    doc.append("\n## Representative line per model (cheapest → priciest)\n")
    for cpq, mid, rec, pin, pout in rows:
        doc.append(f"\n**`{mid}`** ({rec['label']}) — {tier(cpq)} · {('FREE' if cpq==0 else f'~${cpq:.5f}/quip')} · {rec['ok']}/{rec['total']} landed")
        if not rec["lines"]:
            doc.append("> (no successful quip — rate-limited / unavailable)")
        for sc, q, rg in rec["lines"][:3]:
            doc.append(f"> [{sc}] {q}")

    doc.append("\n## Reliability notes\n")
    doc.append("- Free `:free` heavyweights unreliable on OpenRouter: Hermes 3 405B and Llama 3.3 70B returned persistent 429 even with backoff; GLM 4.5 Air `:free` returned 404 (only the paid Air served).")
    doc.append("- Genuinely small models (Nemo 12B, Gemma 12B, Nemotron Nano 9B, Qwen3 14B) were 100% reliable — better bet for the cheap first-pass triage than large-free.")
    doc.append("- Measured real cost: the premium 12-quip Run B (GPT-5.5 Pro, Grok 4.3, etc.) was ~$0.80; the est $/quip column scales from there.")

    Path(args.out).write_text("\n".join(doc), encoding="utf-8")
    print(f"wrote {args.out} — {len(rows)} models")


if __name__ == "__main__":
    main()
