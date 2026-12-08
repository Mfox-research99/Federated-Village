#!/usr/bin/env python3
"""classify_batch2.py — independent blind classification of cb_19..cb_30.

Imports SYSTEM and classify() from classify.py unchanged, so batch 2 is judged by the
identical rubric and the identical substrates as batch 1. Only the case list and the
sealed file differ.
"""
import json, sys, time
from pathlib import Path
from collections import Counter

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.resolve().parents[1] / "tracks" / "path_b"))

from classify import CLASSIFIERS, classify  # noqa: E402
from agents.base import get_api_key  # noqa: E402

CASES = [f"cb_{i}" for i in range(19, 31)]


def main():
    sealed = json.loads((HERE / ".sealed_classes_batch2.json").read_text())["classes"]
    key = get_api_key()
    rows, cost = {}, 0.0
    for cid in CASES:
        text = (HERE / f"{cid}.md").read_text(encoding="utf-8")
        rows[cid] = {}
        for m in CLASSIFIERS:
            try:
                cls, basis, c = classify(m, text, key)
            except Exception as exc:
                cls, basis, c = None, f"ERROR {exc}"[:120], 0
            cost += c or 0
            rows[cid][m] = {"class": cls, "basis": basis}
            print(f"  {cid}  {m.split('/')[-1]:12s} {str(cls):22s} {basis[:60]}", flush=True)

    print("\n" + "=" * 100)
    hdr = f"{'id':7s} {'sealed(Claude)':24s}" + "".join(f"{m.split('/')[-1][:12]:14s}" for m in CLASSIFIERS) + " agreement"
    print(hdr); print("-" * 100)
    tally = Counter()
    for cid in CASES:
        got = [rows[cid][m]["class"] for m in CLASSIFIERS]
        votes = [sealed[cid]] + got
        n = len(set(v for v in votes if v))
        agree = "UNANIMOUS" if n == 1 else ("2-of-3" if len(set(votes)) == 2 else "SPLIT")
        tally[agree] += 1
        print(f"{cid:7s} {sealed[cid]:24s}" + "".join(f"{str(g):14s}" for g in got) + f" {agree}")
    print("-" * 100)
    print(f"unanimous {tally['UNANIMOUS']} · 2-of-3 {tally['2-of-3']} · split {tally['SPLIT']} · ${cost:.4f}")
    print("\nUNANIMOUS cases are the usable labels. Disagreement is evidence of genuine\nambiguity regardless of what the drafter intended.")

    out = HERE / "classification_results_batch2.json"
    out.write_text(json.dumps({"sealed": sealed, "classifiers": CLASSIFIERS,
                               "rows": rows, "cost_usd": cost}, indent=2))
    print(f"\n[OUTPUT] {out}")


if __name__ == "__main__":
    main()
