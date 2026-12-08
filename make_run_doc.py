#!/usr/bin/env python3
"""
make_run_doc.py — assemble a full human-readable run log for a surprise_engine
results JSON: the system prompt, each scenario's exact prompt as sent, the engine
chain, and every model's complete response.

Usage:
  python make_run_doc.py --results /tmp/surprise_v2.json --out "<path>.md" \
      [--compare surprise_engine_results_20260608.json]
"""
import argparse
import json
from pathlib import Path

from comic_reframe import load_lenses, DEFAULT_LENS_DIR, SCENARIOS
from surprise_engine import GRAPH_SYSTEM, build_user_prompt


def find_lens(lens_str, lenses):
    # lens_str == "Author: mechanism"
    author = lens_str.split(":", 1)[0].strip()
    for l in lenses:
        if l["_author"] == author and l.get("mechanism", "") in lens_str:
            return l
    for l in lenses:
        if l["_author"] == author:
            return l
    return {"_author": author, "mechanism": "", "lens_prompt": "", "anti_pattern": ""}


def model_block(r):
    p = r.get("parsed") or {}
    out = [f"**{r['model']}**  ·  placement: `{p.get('placement','?')}`"]
    out.append(f"> {p.get('comic_line') or r.get('raw','[no parse]')}")
    fields = [
        ("angle_used", "angle"),
        ("why_its_funny", "why funny"),
        ("why_it_works", "why it works"),
        ("what_it_reveals", "reveals"),
        ("who_pays_check", "who pays (gate 2)"),
        ("resolves_check", "resolves (gate 1)"),
    ]
    for key, label in fields:
        if p.get(key):
            out.append(f"- *{label}:* {p[key]}")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--compare", default=None, help="optional prior results json for contrast")
    args = ap.parse_args()

    data = json.loads(Path(args.results).read_text())
    lenses = load_lenses(Path(str(DEFAULT_LENS_DIR)))

    # group rows by scenario, preserving order
    scen_order, by_scen = [], {}
    for r in data:
        s = r["scenario"]
        if s not in by_scen:
            by_scen[s] = []
            scen_order.append(s)
        by_scen[s].append(r)

    doc = []
    doc.append("---")
    doc.append("title: Federated Village Humor — Surprise Engine Run Log")
    doc.append("date: 2026-06-09")
    doc.append("tags: [federated-village, humor, surprise-engine, run-log]")
    doc.append("source: claude-code")
    doc.append("---\n")
    doc.append("# Federated Village Humor — Surprise Engine Run Log\n")
    doc.append(
        "Run mode: **hinge-as-suggestion + accessibility rule** (2026-06-09 revision). "
        "The graph collision is offered as an OPTIONAL angle, not a truth to embody; the "
        "Trickster is told to be funny first, for a regular audience, and to never name "
        "the abstract idea or quote a philosopher. Embeddings: `openai/text-embedding-3-small` "
        "via OpenRouter. Generation: Claude Sonnet 4.6, Gemini 3.5 Flash, Kimi K2-0905, GLM 4.7 "
        "(all via OpenRouter).\n"
    )

    doc.append("## System prompt (identical for every model)\n")
    doc.append("```\n" + GRAPH_SYSTEM + "\n```\n")

    for s in scen_order:
        rows = by_scen[s]
        h = rows[0]
        lens = find_lens(h.get("lens", ""), lenses)
        prompt = build_user_prompt(
            SCENARIOS.get(s, "(custom)"), h["seed"], h["punchline"], h["mid"], h["hinge"], lens
        )
        doc.append(f"\n---\n\n## Scenario: `{s}`\n")
        doc.append(f"**Scenario text**\n\n> {SCENARIOS.get(s,'(custom)')}\n")
        doc.append(
            f"**Engine chain** — seed `{h['seed']}` → [`{h['mid']}`] → `{h['punchline']}` "
            f"(distance {h['distance']:.3f}) · lens **{h.get('lens','')}**\n"
        )
        doc.append(f"**Hinge (the suggested angle):** {h['hinge']}\n")
        doc.append("**Exact prompt sent to each model**\n")
        doc.append("```\n" + prompt + "\n```\n")
        doc.append("### Responses\n")
        for r in rows:
            doc.append(model_block(r) + "\n")

    if args.compare and Path(args.compare).exists():
        cmp = json.loads(Path(args.compare).read_text())
        doc.append("\n---\n\n## Appendix — prior run for contrast (erudite, hinge-as-truth)\n")
        cby = {}
        for r in cmp:
            cby.setdefault(r["scenario"], []).append(r)
        for s, rows in cby.items():
            doc.append(f"\n**`{s}`** (seed `{rows[0]['seed']}` → `{rows[0]['punchline']}`)\n")
            for r in rows:
                p = r.get("parsed") or {}
                doc.append(f"- **{r['model']}:** {p.get('comic_line','[no parse]')}")

    Path(args.out).write_text("\n".join(doc), encoding="utf-8")
    print(f"wrote {args.out} ({len(scen_order)} scenarios, {len(data)} responses)")


if __name__ == "__main__":
    main()
