#!/usr/bin/env python3
"""
surprise_engine.py — Stage 2 wired: graph + vectors → Trickster.

The full pipeline, "LLM as part, not whole":

  scenario
   → embed (OpenAI) → nearest Great Idea = SEED
   → constrained walk (graph) → most-distant connected idea = PUNCHLINE,
      bridged by an authored cross-cut gloss = HINGE
   → lens SELECTOR (embedding match) → comic mechanism
   → Trickster (OpenRouter model) verbalizes THAT hinge, contemporary register,
      two gates (resolves? / who pays?)

Embeddings: OpenAI text-embedding-3-small.   Generation: OpenRouter (4 models).

Prereqs: run `python syntopicon_graph.py` and `python syntopicon_embed.py --embed`
first. OPENAI_API_KEY + OPENROUTER_API_KEY in .env.

Usage:
  python surprise_engine.py                      # 3 scenarios × 4 models → JSON
  python surprise_engine.py --out results.json
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from comic_reframe import (
    get_api_key, call_openrouter, load_lenses, parse_json_blob,
    repair_json, DEFAULT_MODELS, DEFAULT_LENS_DIR, SCENARIOS,
)
from syntopicon_embed import (
    get_openai_key, GRAPH_FILE, VECTORS_FILE, build_adj, embed_texts,
)

LENS_VEC_FILE = Path("lens_vectors.npz")


# ─── Trickster system prompt (graph mode: hinge + lens are GIVEN) ──────────────
GRAPH_SYSTEM = """You are the Fool — the Village's comic seat. Your one job is to be FUNNY in a way that reveals the contradiction. Funny first. If a line is clever but not actually funny, it failed.

You will be offered an OPTIONAL ANGLE (a distant idea-collision from the Syntopicon) and ONE comic mechanism. The angle is a SUGGESTION for where the surprise might come from — NOT a truth you must honor. Use it ONLY if it makes the line funnier and lands for a regular audience. You are free to ignore it completely and just be funny about the scenario. When in doubt, drop the angle and get the laugh.

WHO YOU'RE TALKING TO — HARD RULE:
- Regular people, not a seminar. Lowest-common-denominator-but-sharp: the way a quick friend or a good late-night monologue talks. Everyday, of-the-moment references (rent, gym memberships, group chats, parking, customer service, fine print).
- NEVER name the abstract idea, and NEVER name or quote a philosopher, theologian, or historical figure (no Augustine, Nietzsche, Plato, "the soul," "the fiscal soul," "ontological," etc.). If the angle is about death, say it the way people say it (early grave, getting your wings early, checking out), not in seminary words. Erudition is the enemy of the laugh. Quoting Augustine works among bishops, not people.
- Concrete and mundane beats abstract and grand. A spreadsheet, a coupon, a bus transfer — not a Form or a Monarchy.

YOUR STANDING (the Fool's Charter):
- License to speak, but NO vote and NO power. Mock the king; never take the crown.
- Punch UP (power, pretension, the institution itself), NEVER DOWN (the vulnerable, the suffering, anyone who can't answer back).
- Compression IS the mechanism. Short. If it needs a paragraph, you haven't found the line. Aim for one or two sentences a person would actually repeat to a friend.

THE TWO GATES — apply before output:
- GATE 1 (lands?): is it actually funny AND does the turn resolve (surprising, then obvious)? A true-but-unfunny line is a rejected line.
- GATE 2 (who pays?): target is power/pretension; no vulnerable party pays for the laugh.

Output STRICT JSON only, no prose, no code fences. EVERY string value double-quoted and escaped. Schema:
{
  "comic_line": "the line — short, everyday, repeatable",
  "angle_used": "the suggested angle, or 'ignored — went straight at the scenario'",
  "why_its_funny": "one sentence",
  "what_it_reveals": "the contradiction exposed, one sentence",
  "who_pays_check": "gate 2",
  "placement": "margin | surface | rejected"
}"""


def build_user_prompt(scenario, seed, punchline, mid, hinge, lens):
    return f"""SCENARIO:
{scenario}

OPTIONAL ANGLE (a suggestion only — use it if it makes the line funnier, otherwise ignore it; never name these ideas or any philosopher in your line):
  a distant connection: {seed} ↔ {punchline}, via {mid}
  the gist: {hinge}

COMIC MECHANISM (borrow the move, not the voice):
  {lens['_author']}: {lens.get('mechanism','')}
  how: {lens.get('lens_prompt','')}
  never: {lens.get('anti_pattern','')}

Write ONE short, genuinely funny line a regular person would repeat. Everyday language, no erudition, no naming the ideas above. STRICT JSON, both gates."""


def load_idea_vectors():
    if not VECTORS_FILE.exists():
        sys.exit("syntopicon_vectors.npz missing — run: python syntopicon_embed.py --embed")
    d = np.load(VECTORS_FILE, allow_pickle=True)
    names = list(d["names"])
    return names, d["vectors"], {n: i for i, n in enumerate(names)}


def load_lens_vectors(lenses, oai_key):
    texts = [f"{l.get('mechanism','')}. {l.get('lens_prompt','')}" for l in lenses]
    if LENS_VEC_FILE.exists():
        d = np.load(LENS_VEC_FILE, allow_pickle=True)
        if int(d["count"]) == len(lenses):
            return d["vectors"]
    M = embed_texts(texts, oai_key)
    np.savez(LENS_VEC_FILE, vectors=M, count=len(lenses))
    return M


def best_path(seed, adj, gloss, idea_M, idx):
    """Most-distant connected punchline from seed (returns dist, mid, end, hinge)."""
    direct = adj[seed]
    best = None
    for mid in direct:
        for end in adj[mid]:
            if end == seed or end in direct or end not in idx:
                continue
            dist = 1.0 - float(idea_M[idx[seed]] @ idea_M[idx[end]])
            if best is None or dist > best[0]:
                best = (dist, mid, end, gloss.get(frozenset((seed, mid)), ""))
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="self,left,right")
    ap.add_argument("--models", default="Claude,Gemini,Kimi,GLM")
    ap.add_argument("--out", default="surprise_engine_results.json")
    ap.add_argument("--repair-model", default="anthropic/claude-sonnet-4.6")
    args = ap.parse_args()

    graph = json.loads(GRAPH_FILE.read_text())
    adj, gloss = build_adj(graph["edges"])
    idea_names, idea_M, idx = load_idea_vectors()
    lenses = load_lenses(Path(str(DEFAULT_LENS_DIR)))

    oai_key = get_openai_key()
    or_key = get_api_key()
    lens_M = load_lens_vectors(lenses, oai_key)

    scenarios = {k: SCENARIOS[k] for k in args.scenarios.split(",") if k in SCENARIOS}
    models = {n.strip(): DEFAULT_MODELS.get(n.strip(), n.strip()) for n in args.models.split(",")}

    # Embed all scenario texts at once
    skeys = list(scenarios)
    svecs = embed_texts([scenarios[k] for k in skeys], oai_key)

    collected = []
    for si, skey in enumerate(skeys):
        svec = svecs[si]
        seed = idea_names[int(np.argmax(idea_M @ svec))]
        path = best_path(seed, adj, gloss, idea_M, idx)
        if not path:
            print(f"[{skey}] no path from seed {seed}", file=sys.stderr)
            continue
        dist, mid, punchline, hinge = path
        # lens selection: nearest lens to (scenario + hinge)
        hv = embed_texts([scenarios[skey] + " " + hinge], oai_key)[0]
        lens = lenses[int(np.argmax(lens_M @ hv))]

        print(f"\n══ [{skey}] seed={seed} → [{mid}] → {punchline} (dist {dist:.3f}) | "
              f"lens={lens['_author']}:{lens.get('mechanism','')[:40]}")
        print(f"   hinge: {hinge[:120]}")

        user = build_user_prompt(scenarios[skey], seed, punchline, mid, hinge, lens)
        for mname, mid_model in models.items():
            try:
                raw = call_openrouter(user, mid_model, GRAPH_SYSTEM, or_key, stream=False)
                parsed = parse_json_blob(raw)
                if parsed is None and args.repair_model:
                    parsed = repair_json(raw, or_key, args.repair_model)
            except Exception as e:
                parsed, raw = None, f"[ERROR] {e}"
            line = (parsed or {}).get("comic_line", "[noparse]") if parsed else "[noparse]"
            plc = (parsed or {}).get("placement", "?")
            print(f"   {mname:<7} ({plc}): {line}")
            collected.append({
                "scenario": skey, "seed": seed, "mid": mid, "punchline": punchline,
                "distance": dist, "hinge": hinge,
                "lens": f"{lens['_author']}: {lens.get('mechanism','')}",
                "model": mname, "model_id": mid_model, "parsed": parsed, "raw": raw,
            })

    Path(args.out).write_text(json.dumps(collected, indent=2, ensure_ascii=False))
    print(f"\n[wrote {len(collected)} results to {args.out}]")


if __name__ == "__main__":
    main()
