#!/usr/bin/env python3
"""
warrant_consensus.py — read a panel's Warrant audits and analyze CONSENSUS.

The thesis: one cheap small model is noisy, but the AGREEMENT across a cheap
panel is signal — a quick, cheap jury pass. High agreement = trust it; a split =
"hung jury" = escalate to the Village / a bigger model.

Reads a small-panel results json (and optionally a flagship json for reference),
emits a consensus doc + summary.

Usage:
  python warrant_consensus.py --panel /tmp/warrant_small.json \
      --reference warrant_audit_results_20260610.json --doc "<path>.md"
"""
import argparse
import json
from collections import Counter
from pathlib import Path

ELEMENTS = ["idea", "plan", "evidence", "novelty"]
TIER_ORDER = ["easy_bad", "easy_good", "mid_bad", "mid_good", "hard_mixed", "hard_trap"]


def load_panel(fn):
    """scenario -> list of (voice, parsed)"""
    by = {}
    meta = {}
    for r in json.loads(Path(fn).read_text()):
        by.setdefault(r["scenario"], []).append((r["voice"], r.get("parsed")))
        meta[r["scenario"]] = {"tier": r["tier"], "gt_overall": r["gt_overall"], "gt_weak": set(r["gt_weak"])}
    return by, meta


def consensus(rows):
    """rows = list of (voice, parsed). Return overall-majority, agreement, per-element weak fraction."""
    overalls = [(p or {}).get("overall") for _, p in rows if p]
    n = len(overalls)
    oc = Counter(overalls)
    maj, maj_n = (oc.most_common(1)[0] if oc else ("?", 0))
    elem_weak = {}
    for e in ELEMENTS:
        wk = sum(1 for _, p in rows if p and ((p.get("elements", {}) or {}).get(e, {}) or {}).get("verdict") in ("weak", "absent"))
        elem_weak[e] = (wk, n)
    return maj, maj_n, n, oc, elem_weak


def conf_label(maj_n, n):
    if n == 0:
        return "no data"
    if maj_n == n:
        return "UNANIMOUS"
    if maj_n / n >= 0.6:
        return f"strong {maj_n}/{n}"
    return f"SPLIT {maj_n}/{n} (hung → escalate)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", required=True)
    ap.add_argument("--reference", default=None, help="flagship results json for comparison")
    ap.add_argument("--doc", default=None)
    args = ap.parse_args()

    by, meta = load_panel(args.panel)
    ref_by = ref_meta = None
    if args.reference and Path(args.reference).exists():
        ref_by, ref_meta = load_panel(args.reference)

    summary = []
    doc = ["---", "title: The Warrant — Cheap-Jury Consensus", "date: 2026-06-10",
           "tags: [federated-village, warrant, consensus, jury]", "source: claude-code", "---", "",
           "# The Warrant — Cheap-Jury Consensus\n",
           "Small-model panel audits each scenario; we read the **agreement**, not the individual. "
           "Unanimous/strong = trustable cheap pass; a split = hung jury → escalate.\n",
           "## Summary\n",
           "| Scenario | ground truth | cheap-jury consensus | confidence | matches GT? | flagship maj |",
           "|---|---|---|---|:--:|---|"]

    panel_match = 0
    for sc in [s for s in TIER_ORDER if s in by]:
        rows = by[sc]
        maj, maj_n, n, oc, elem_weak = consensus(rows)
        m = meta[sc]
        match = "✅" if maj == m["gt_overall"] else "❌"
        if maj == m["gt_overall"]:
            panel_match += 1
        ref_maj = "—"
        if ref_by and sc in ref_by:
            rm, rmn, rn, roc, _ = consensus(ref_by[sc])
            ref_maj = f"{rm} ({rmn}/{rn})"
        summary.append((m["tier"], m["gt_overall"], maj, conf_label(maj_n, n), match, ref_maj))
        doc.append(f"| {m['tier']} | `{m['gt_overall']}` | `{maj}` {dict(oc)} | {conf_label(maj_n,n)} | {match} | {ref_maj} |")

    doc.append(f"\n**Cheap-jury consensus matched ground truth on {panel_match}/{len(by)} scenarios.**\n")

    doc.append("## Per-scenario element convergence\n")
    for sc in [s for s in TIER_ORDER if s in by]:
        rows = by[sc]
        maj, maj_n, n, oc, elem_weak = consensus(rows)
        m = meta[sc]
        doc.append(f"\n### {m['tier']} — consensus `{maj}` ({conf_label(maj_n,n)})  · GT `{m['gt_overall']}`, weak=`{sorted(m['gt_weak']) or 'none'}`")
        doc.append("element flagged-weak by the panel (fraction):")
        for e in ELEMENTS:
            wk, tot = elem_weak[e]
            star = " ⬅ GT-weak" if e in m["gt_weak"] else ""
            doc.append(f"- {e}: {wk}/{tot}{star}")
        doc.append("votes: " + ", ".join(f"{v}={(p or {}).get('overall','?')}" for v, p in rows))

    if args.doc:
        Path(args.doc).write_text("\n".join(doc), encoding="utf-8")
        print(f"[doc → {args.doc}]")

    print(f"\nCheap-jury consensus vs ground truth: {panel_match}/{len(by)}")
    for tier, gt, maj, conf, match, ref in summary:
        print(f"  {tier:<11} GT={gt:<7} consensus={maj:<7} [{conf}] {match}  flagship={ref}")


if __name__ == "__main__":
    main()
