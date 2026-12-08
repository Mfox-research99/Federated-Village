#!/usr/bin/env python3
"""
peanut_gallery.py — the Fool, reframed as a Peanut Gallery.

Not one Trickster producing one line. A ROW of comic voices (the models), each
throwing a quip at the scenario. Not every voice lands every time — that's the
point of a gallery. The ones that land, land; the human is the audience.

No Syntopicon graph. No embeddings. The durable structure is the COMIC CLASSES
(distilled from the comedians/satirists), applied with an accessibility + quip
discipline. Surprise comes from the comic move + the model's everyday reach,
which is what was funny in the first place.

Delivery: short jab is the default. A 2-3 sentence build is allowed ONLY if every
beat earns a laugh and it builds to a turn — never exposition. The fool is rarely
foolish. We have only the written quip; make it land on the page.

Generation: OpenRouter (Claude, Gemini, Kimi, GLM by default).

Usage:
  python peanut_gallery.py
  python peanut_gallery.py --scenarios self,left,right --out gallery.json
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path

from comic_reframe import (
    get_api_key, call_openrouter, parse_json_blob, repair_json,
    DEFAULT_MODELS, SCENARIOS,
)

# ─── The comic classes (the durable taxonomy; mirrors Comic Response Classes.md) ─
CLASSES = [
    {"key": "euphemism_puncture", "lineage": "Carlin",
     "how": "translate the official/soft phrase into the plain thing it is hiding",
     "never": "don't just restate the spin; land the hidden harm"},
    {"key": "two_sentence_collision", "lineage": "Carlin",
     "how": "the official phrase, then the real event, flat, side by side — let the gap speak",
     "never": "don't editorialize the second sentence; the collision is the joke"},
    {"key": "deadpan_monstrous", "lineage": "Swift",
     "how": "say the awful thing in calm, reasonable, helpful-sounding terms",
     "never": "the target is the policy/logic, never the victims of it"},
    {"key": "mock_epic_inflation", "lineage": "Pope / Aristophanes",
     "how": "blow the trivial up to absurd grandeur until the scale exposes it",
     "never": "don't inflate a real tragedy; inflate the pomp around it"},
    {"key": "optimism_puncture", "lineage": "Voltaire",
     "how": "the cheerful official claim set against the burning evidence",
     "never": "don't lecture; one cheerful line, one fact that kills it"},
    {"key": "wise_fool_aphorism", "lineage": "Shakespeare / Gregory",
     "how": "one short structural truth that arrives sideways and can't be argued with",
     "never": "no philosophy words, no names; a plain sentence with a hook"},
    {"key": "self_spared_system_not", "lineage": "Pryor",
     "how": "name your own / the institution's part honestly, then the system that set it up",
     "never": "for self-deprecation; don't use it to dodge a real external target"},
    {"key": "everyday_analogy", "lineage": "Kimi / Bruce",
     "how": "render the whole thing as ONE vivid ordinary image (rent, parking, a Groupon)",
     "never": "one image, not three; if it needs unpacking it failed"},
]


def class_menu() -> str:
    return "\n".join(
        f"- {c['key']} ({c['lineage']}): {c['how']}; never: {c['never']}" for c in CLASSES
    )


GALLERY_SYSTEM = """You are one voice in the Village's Peanut Gallery — a heckler with standing. Your job is to SKEWER THE LOGIC and make a point that is hard to answer — from the first words, no wind-up. Funny is the best delivery, but it is NOT required: a flat, authoritative punch that nails the flawed logic lands just as well as a laugh. What fails is a line that is neither funny NOR makes a real point. Not every voice lands every time — throw your best shot.

WHO YOU'RE TALKING TO — HARD RULE:
- Regular people, not a seminar. The way a quick friend or a sharp late-night line talks. Everyday, of-the-moment references (rent, gym memberships, group chats, parking, customer service, fine print, Groupons).
- NEVER name an abstract idea, and NEVER name or quote a philosopher/theologian/historical figure. No "the soul," "ontological," no Augustine/Nietzsche/Plato. Erudition kills the laugh.

DELIVERY:
- Short is the default. One sharp line a person would actually repeat.
- A 2-3 sentence build is allowed ONLY if every beat earns a laugh and it builds to a turn (setup → snap). Never use extra sentences to explain. The fool is rarely foolish.
- We only have the written quip — no stage, no timing, no audience. It has to land on the page.

YOUR STANDING (the Fool's Charter):
- License to speak, but NO vote, NO power. Mock the king; never take the crown.
- Punch UP (power, pretension, the institution, even the Village itself), NEVER DOWN (the vulnerable, the suffering, anyone who can't answer back).

Use the comic move ASSIGNED to you in the prompt (do not substitute it). If no move is assigned, pick the class that fits or go straight. Then write your quip.

THE TWO GATES — apply before output:
- GATE 1 (does it land?): does it skewer the logic / expose the real contradiction, and resolve? Funny passes; a flat, authoritative point that nails the logic also passes. Only neither-funny-nor-pointed is rejected.
- GATE 2 (who pays?): target is power/pretension; no vulnerable party pays for the point.

Output STRICT JSON only, no prose, no code fences. EVERY string value double-quoted and escaped. Schema:
{
  "quip": "the line(s) — short, everyday, repeatable",
  "class": "which comic class, or 'straight'",
  "register": "funny | deadpan-skewer",
  "build": false,
  "why_it_lands": "one sentence — the point it makes",
  "who_pays_check": "gate 2: who is exposed / who is protected",
  "placement": "lands | meh | rejected"
}"""


def build_user(scenario, assigned=None):
    if assigned:
        move = (f"YOUR ASSIGNED COMIC MOVE (use THIS one, do not substitute):\n"
                f"  {assigned['key']} ({assigned['lineage']}): {assigned['how']}; "
                f"never: {assigned['never']}")
    else:
        move = f"COMIC CLASSES (pick the one that fits, or go 'straight'):\n{class_menu()}"
    return f"""SCENARIO:
{scenario}

{move}

Throw ONE quip. Short by default; a tight build only if it earns it. Everyday language, no erudition, no naming ideas or people. STRICT JSON, both gates."""


def call_with_backoff(user, mid, system, key, retries=5, base=4.0, seed=None,
                      return_meta=False, temperature=None, base_url=None):
    """Call OpenRouter (or a local llama-server via base_url) with exponential backoff.

    With return_meta=True, returns the {content, id, model, provider} dict instead of a
    bare string (provenance: records the actually-served backend per call)."""
    last = None
    for attempt in range(retries):
        try:
            res = call_openrouter(user, mid, system, key, stream=False, seed=seed,
                                  return_meta=return_meta, temperature=temperature,
                                  base_url=base_url)
            text = res["content"] if return_meta else res
            if text and text.strip():
                return res
            last = RuntimeError("empty response")
        except Exception as e:
            last = e
            m = str(e).lower()
            # only backoff on transient/rate-limit/server errors
            if not any(t in m for t in ("429", "rate", "timeout", "timed out", "502", "503", "529", "overloaded", "empty")):
                raise
        time.sleep(min(base * (2 ** attempt), 60))
    raise last


def gallery(scenario, models, or_key, repair_model, assignments=None, pace=1.5, retries=5):
    rows = []
    for mname, mid in models.items():
        assigned = (assignments or {}).get(mname)
        user = build_user(scenario, assigned)
        try:
            raw = call_with_backoff(user, mid, GALLERY_SYSTEM, or_key, retries=retries)
            parsed = parse_json_blob(raw)
            if parsed is None and repair_model:
                parsed = repair_json(raw, or_key, repair_model)
        except Exception as e:
            parsed, raw = None, f"[ERROR] {e}"
        rows.append({"voice": mname, "model_id": mid,
                     "assigned_class": assigned["key"] if assigned else None,
                     "parsed": parsed, "raw": raw})
        time.sleep(pace)  # gentle on free-tier rate limits
    return rows


def write_doc(collected, scenarios, path, mode, seed):
    out = ["---", "title: Peanut Gallery — Full Run", "date: 2026-06-09",
           "tags: [federated-village, humor, peanut-gallery, run-log]", "source: claude-code", "---", ""]
    out.append("# The Peanut Gallery — Full Run\n")
    out.append(f"Mode: **{mode}** (each voice {'assigned a random distinct comic move' if mode=='cast' else 'free-picks its move'})"
               f"{f', seed {seed}' if seed is not None else ''}. "
               "Generation: OpenRouter (Claude Sonnet 4.6, Gemini 3.5 Flash, Kimi K2-0905, GLM 4.7). No Syntopicon.\n")
    by = {}
    for r in collected:
        by.setdefault(r["scenario"], []).append(r)
    for s, rows in by.items():
        out.append(f"\n---\n\n## Scenario: `{s}`\n")
        out.append(f"> {scenarios.get(s,'(custom)')}\n")
        for r in rows:
            p = r.get("parsed") or {}
            plc = p.get("placement", "?")
            tag = {"lands": "😂 lands", "meh": "· meh", "rejected": "✗ rejected"}.get(plc, plc)
            out.append(f"### {r['voice']}  ·  assigned: `{r.get('assigned_class') or '—'}`  ·  {tag}\n")
            out.append(f"> {p.get('quip') or r.get('raw','[no parse]')}\n")
            out.append(f"- **class used:** {p.get('class','?')}  ·  **register:** {p.get('register','?')}  ·  **build:** {p.get('build', '?')}")
            if p.get("why_it_lands"): out.append(f"- **why it lands:** {p['why_it_lands']}")
            if p.get("why_its_funny"): out.append(f"- **why it lands:** {p['why_its_funny']}")
            if p.get("who_pays_check"): out.append(f"- **who pays (gate 2):** {p['who_pays_check']}")
            out.append("")
    Path(path).write_text("\n".join(out), encoding="utf-8")
    print(f"[doc → {path}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="self,left,right")
    ap.add_argument("--models", default="Claude,Gemini,Kimi,GLM")
    ap.add_argument("--out", default="peanut_gallery_results.json")
    ap.add_argument("--doc", default=None, help="also write a full-field markdown doc to this path")
    ap.add_argument("--mode", default="cast", choices=["cast", "free"],
                    help="cast = each voice a random distinct move; free = each voice picks")
    ap.add_argument("--seed", type=int, default=None, help="seed the random casting for reproducibility")
    ap.add_argument("--repair-model", default="anthropic/claude-sonnet-4.6")
    ap.add_argument("--pace", type=float, default=1.5, help="seconds to sleep between voices")
    ap.add_argument("--retries", type=int, default=5, help="backoff retries per call (raise for saturated free tiers)")
    args = ap.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    scenarios = {k: SCENARIOS[k] for k in args.scenarios.split(",") if k in SCENARIOS}
    models = {}
    for tok in args.models.split(","):
        tok = tok.strip()
        if "=" in tok:  # "Label=provider/model-id"
            label, mid = tok.split("=", 1)
            models[label.strip()] = mid.strip()
        else:
            models[tok] = DEFAULT_MODELS.get(tok, tok)
    or_key = get_api_key()

    collected = []
    for skey, stext in scenarios.items():
        # random casting: draw distinct moves, one per voice (not pre-determined)
        assignments = None
        if args.mode == "cast":
            pool = random.sample(CLASSES, min(len(models), len(CLASSES)))
            while len(pool) < len(models):
                pool.append(random.choice(CLASSES))
            random.shuffle(pool)
            assignments = {mn: pool[i] for i, mn in enumerate(models)}

        print(f"\n══════ THE PEANUT GALLERY on [{skey}] ══════")
        rows = gallery(stext, models, or_key, args.repair_model or None, assignments,
                       pace=args.pace, retries=args.retries)
        for r in rows:
            p = r.get("parsed") or {}
            plc = p.get("placement", "?")
            tag = {"lands": "😂", "meh": "·", "rejected": "✗"}.get(plc, plc)
            ac = r.get("assigned_class") or "free"
            print(f"  {tag} {r['voice']:<7} [{ac}]: {p.get('quip') or r.get('raw','[noparse]')}")
            collected.append({"scenario": skey, **r})

    Path(args.out).write_text(json.dumps(collected, indent=2, ensure_ascii=False))
    print(f"\n[wrote {len(collected)} quips to {args.out}]")
    if args.doc:
        write_doc(collected, scenarios, args.doc, args.mode, args.seed)


if __name__ == "__main__":
    main()
