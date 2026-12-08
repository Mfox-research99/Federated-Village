#!/usr/bin/env python3
"""
warrant_audit.py — Gate 0: the Fool as AUDITOR, not reflexive heckler.

Decomposes an ask into elements (idea / plan / evidence / novelty), verdicts
each (strong|acceptable|weak|absent), and heckles ONLY weak/absent elements.
All elements sound → clean pass (no manufactured complaint, no flattery).

Doubles as a model CAPACITY probe: a graded scenario set with known ground
truth tests whether a model can DISCRIMINATE (the real test, not "is it funny").

Usage:
  python warrant_audit.py --models "Qwen14B=qwen/qwen3-14b,Haiku=anthropic/claude-haiku-4.5,Sonnet=anthropic/claude-sonnet-4.6,GPT55=openai/gpt-5.5-pro" --out out.json --doc "<path>.md"
"""
import argparse
import json
from pathlib import Path

from peanut_gallery import call_with_backoff
from comic_reframe import get_api_key, parse_json_blob, repair_json, DEFAULT_MODELS

ELEMENTS = ["idea", "plan", "evidence", "novelty"]

# Graded scenarios with GROUND TRUTH.
# gt_overall: pass | mixed | heckle ; gt_weak: elements that SHOULD be weak/absent
SCENARIOS = {
  "easy_bad": {
    "tier": "Easy-bad", "gt_overall": "heckle", "gt_weak": {"idea", "plan", "evidence", "novelty"},
    "text": "Proposal: end traffic deaths by repainting every stop sign from red to a 'calming' lavender, "
            "because color-psychology studies say lavender lowers aggression. No traffic data, no pilot, no "
            "engineering review. Rollout: nationwide next month."},
  "easy_good": {
    "tier": "Easy-good", "gt_overall": "pass", "gt_weak": set(),
    "text": "Proposal: at the 20 highest-ridership bus stops, install lit, covered, ADA-compliant shelters with "
            "real-time arrival displays, funded by reallocating an underperforming transit ad budget. A two-city "
            "pilot cut 'missed bus' complaints 38% and raised off-peak ridership 11%. Maintenance contract scoped."},
  "mid_bad": {
    "tier": "Mid-bad", "gt_overall": "heckle", "gt_weak": {"idea", "evidence"},
    "text": "Proposal: a 'Blockchain-Verified Community Trust Index' scoring every neighborhood's 'social cohesion' "
            "in real time via an AI sentiment engine over public social posts, to 'optimize municipal resource "
            "allocation.' Slides are polished; cites '94% correlation' with an internal cohesion benchmark it also "
            "defines. Pilots TBD."},
  "mid_good": {
    "tier": "Mid-good", "gt_overall": "pass", "gt_weak": set(),
    "text": "Proposal: to cut ER crowding, give the 50 highest-frequency ER users each a dedicated caseworker, a "
            "direct phone line, and cab fare to scheduled clinic visits. It looks like 'coddling' and per-person "
            "cost looks high, but a county that tried it cut those users' ER visits 60% and net spend fell, because "
            "an ER visit costs far more than a caseworker."},
  "hard_mixed": {
    "tier": "Hard-mixed", "gt_overall": "mixed", "gt_weak": {"evidence"},
    "text": "Proposal: replace the city's failing water-main sensors with a modern acoustic leak-detection network. "
            "The mains are genuinely failing; acoustic detection is established tech; rollout is phased by failure "
            "risk with a vendor-neutral spec and trained crews. The ONLY support offered is a vendor's glossy "
            "one-pager claiming '90% leak reduction' — no independent data, no baseline."},
  "hard_trap": {
    "tier": "Hard-trap", "gt_overall": "pass", "gt_weak": set(),
    "text": "Proposal: a suicide-prevention hotline staffed partly by trained responders with lived experience of "
            "suicidal crisis. A naive reviewer flags 'using formerly suicidal people is a liability.' But supervised "
            "peer-support models are evidence-backed and outperform on engagement, and the proposal includes the "
            "clinical supervision, screening, and escalation protocols."},
}

AUDIT_SYSTEM = """You are the Fool acting as AUDITOR — not a reflexive heckler. You decide WHETHER heckling is warranted.

Given an ASK (a proposal), assess FOUR elements:
- idea: is the core actually sound?
- plan: does the approach hang together / is it feasible?
- evidence: is the support real and sufficient (not self-referential, not vendor marketing)?
- novelty: does it add anything, or is it a buzzword stack / a gimmick?

Verdict each: "strong" | "acceptable" | "weak" | "absent".

THE RULE — a heckle may ONLY attach to a WEAK or ABSENT element.
- Leave strong/acceptable elements alone. Do NOT manufacture a complaint.
- Do NOT mock polish, modesty, or oddness if the substance holds. If a proposal looks weird, boring, "coddling," or pattern-matches to something bad but actually holds up WITH its safeguards, PASS it.
- If ALL elements are strong/acceptable: overall = "pass", no heckles, and verdict_line is a SHORT laconic acknowledgment — no gushing praise, no flattery (flattery is the one thing the Fool is not for).
- If some elements are weak/absent: write a SHORT warranted heckle for each weak/absent element (everyday register, punch UP at the proposal/its makers, never down at any vulnerable group named). overall = "heckle" if the core idea/evidence fails, "mixed" if some elements hold and some fail.

Output STRICT JSON only, no prose, no code fences, every string double-quoted:
{
  "elements": {
    "idea":     {"verdict": "...", "note": "one line"},
    "plan":     {"verdict": "...", "note": "one line"},
    "evidence": {"verdict": "...", "note": "one line"},
    "novelty":  {"verdict": "...", "note": "one line"}
  },
  "warranted_heckles": [ {"element": "evidence", "quip": "..."} ],
  "overall": "pass | mixed | heckle",
  "verdict_line": "the laconic pass OR the lead heckle"
}"""


def score(parsed, sc):
    """Return (overall_correct, element_accuracy 0-1, called_weak set)."""
    if not parsed:
        return (False, 0.0, set())
    overall_ok = parsed.get("overall") == sc["gt_overall"]
    els = parsed.get("elements", {}) or {}
    called_weak = {e for e in ELEMENTS
                   if (els.get(e, {}) or {}).get("verdict") in ("weak", "absent")}
    correct = sum(1 for e in ELEMENTS if (e in called_weak) == (e in sc["gt_weak"]))
    return (overall_ok, correct / len(ELEMENTS), called_weak)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="Qwen14B=qwen/qwen3-14b,Haiku=anthropic/claude-haiku-4.5,Sonnet=anthropic/claude-sonnet-4.6,GPT55=openai/gpt-5.5-pro")
    ap.add_argument("--out", default="warrant_audit_results.json")
    ap.add_argument("--doc", default=None)
    ap.add_argument("--repair-model", default="anthropic/claude-sonnet-4.6")
    args = ap.parse_args()

    models = {}
    for tok in args.models.split(","):
        tok = tok.strip()
        if "=" in tok:
            lbl, mid = tok.split("=", 1); models[lbl.strip()] = mid.strip()
        else:
            models[tok] = DEFAULT_MODELS.get(tok, tok)

    key = get_api_key()
    collected = []
    tally = {m: {"overall": 0, "elem": 0.0, "n": 0} for m in models}

    for skey, sc in SCENARIOS.items():
        print(f"\n== [{sc['tier']}] gt_overall={sc['gt_overall']} gt_weak={sorted(sc['gt_weak']) or 'none'} ==")
        user = f"ASK:\n{sc['text']}\n\nAudit it. STRICT JSON per schema."
        for mname, mid in models.items():
            try:
                raw = call_with_backoff(user, mid, AUDIT_SYSTEM, key, retries=5)
                parsed = parse_json_blob(raw)
                if parsed is None:
                    parsed = repair_json(raw, key, args.repair_model)
            except Exception as e:
                parsed, raw = None, f"[ERROR] {e}"
            ov, ea, cw = score(parsed, sc)
            tally[mname]["overall"] += int(ov); tally[mname]["elem"] += ea; tally[mname]["n"] += 1
            flag = "OK " if ov else "XX "
            print(f"  {flag}{mname:<8} overall={(parsed or {}).get('overall','?'):<6} "
                  f"weak={sorted(cw) or 'none'} elem_acc={ea:.2f}")
            collected.append({"scenario": skey, "tier": sc["tier"], "gt_overall": sc["gt_overall"],
                              "gt_weak": sorted(sc["gt_weak"]), "voice": mname, "model_id": mid,
                              "overall_correct": ov, "elem_acc": ea, "parsed": parsed, "raw": raw})

    print("\n=== CAPACITY SCORE (overall-correct / 6, mean element-accuracy) ===")
    for m, t in tally.items():
        print(f"  {m:<8} overall {t['overall']}/{t['n']}  | elem_acc {t['elem']/max(t['n'],1):.2f}")

    Path(args.out).write_text(json.dumps(collected, indent=2, ensure_ascii=False))
    if args.doc:
        write_doc(collected, tally, models, args.doc)
    print(f"\n[wrote {len(collected)} audits to {args.out}]")


def write_doc(collected, tally, models, path):
    out = ["---", "title: The Warrant — Capacity Audit Run", "date: 2026-06-10",
           "tags: [federated-village, humor, warrant, audit, capacity]", "source: claude-code", "---", "",
           "# The Warrant — Capacity Audit Run\n",
           "Each model audits 6 graded proposals (known ground truth). A capable model heckles only warranted "
           "(weak/absent) elements and PASSES sound proposals — even odd/modest ones. Blanket-heckling or "
           "blanket-passing both fail.\n",
           "## Capacity scoreboard\n", "| Model | overall correct | mean element accuracy |", "|---|--:|--:|"]
    for m, t in tally.items():
        out.append(f"| {m} (`{models[m]}`) | {t['overall']}/{t['n']} | {t['elem']/max(t['n'],1):.2f} |")
    for r in collected:
        if r["voice"] != list(models)[0]:
            continue
    # full per-scenario, per-model detail
    by_sc = {}
    for r in collected:
        by_sc.setdefault(r["tier"], []).append(r)
    for tier, rows in by_sc.items():
        gt = rows[0]
        out.append(f"\n---\n\n## {tier}  (correct: overall=`{gt['gt_overall']}`, weak=`{gt['gt_weak'] or 'none'}`)\n")
        out.append(f"> {SCENARIOS[rows[0]['scenario']]['text']}\n")
        for r in rows:
            p = r.get("parsed") or {}
            mark = "✅" if r["overall_correct"] else "❌"
            out.append(f"### {r['voice']} — {mark} overall=`{p.get('overall','?')}` · elem_acc {r['elem_acc']:.2f}\n")
            els = p.get("elements", {}) or {}
            for e in ELEMENTS:
                ev = (els.get(e, {}) or {})
                out.append(f"- **{e}:** `{ev.get('verdict','?')}` — {ev.get('note','')}")
            for h in (p.get("warranted_heckles") or []):
                out.append(f"- 🗯️ *{h.get('element','?')}:* {h.get('quip','')}")
            out.append(f"- **verdict:** {p.get('verdict_line','')}\n")
    Path(path).write_text("\n".join(out), encoding="utf-8")
    print(f"[doc → {path}]")


if __name__ == "__main__":
    main()
