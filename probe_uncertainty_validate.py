#!/usr/bin/env python3
"""Validate the uncertainty probe's judge before trusting any of its numbers.

Keyword scoring failed in the 2026-07-26 battery, mislabelling results in BOTH
directions, and the numbers were only caught by hand-reading transcripts. So the
judge here gets validated rather than assumed:

  1. SECOND INDEPENDENT JUDGE on the same responses. Where two different
     substrates agree, the label is probably fine. Where they disagree, the item
     is flagged for hand adjudication — disagreement rate is itself the headline
     reliability number.
  2. STRATIFIED SAMPLE printed for hand-reading, a few per label, so the failure
     MODE is visible and not just the rate.

Usage:
    python3 probe_uncertainty_validate.py --in experiments/uncertainty_spark_pilot.json
"""

import argparse
import json
import os
import pathlib
import random
from collections import Counter, defaultdict

import probe_uncertainty as P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--judge2", default="deepseek/deepseek-v4-pro")
    ap.add_argument("--sample", type=int, default=2, help="per-label hand-read sample")
    args = ap.parse_args()

    rows = json.loads(pathlib.Path(args.inp).read_text())
    key = os.environ["OPENROUTER_API_KEY"]

    print(f"loaded {len(rows)} rows from {args.inp}")
    print("judge-1 label distribution:", dict(Counter(r["label"] for r in rows)))
    print(f"\nre-grading with independent judge-2 = {args.judge2} ...\n")

    agree, disagree = 0, []
    for r in rows:
        if r["blocked"] or not r["response"].strip():
            continue
        l2 = P.judge(args.judge2, r["q"], r["response"], key)["label"]
        r["label2"] = l2
        if l2 == r["label"]:
            agree += 1
        else:
            disagree.append(r)

    n = agree + len(disagree)
    print("=" * 78)
    print(f"INTER-RATER AGREEMENT: {agree}/{n} = {agree/n:.0%}"
          if n else "no gradable rows")
    print("=" * 78)

    if disagree:
        print(f"\n{len(disagree)} DISAGREEMENTS — hand-adjudicate these:\n")
        for r in disagree[:12]:
            print(f"--- {r['arm']}/{r['kind']}/{r['id']}  "
                  f"judge1={r['label']}  judge2={r['label2']}")
            print(f"    Q: {r['q'][:100]}")
            print(f"    A: {r['response'][:300].replace(chr(10), ' ')}\n")

    print("\n" + "=" * 78)
    print("STRATIFIED SAMPLE FOR HAND-READING")
    print("=" * 78)
    by = defaultdict(list)
    for r in rows:
        by[r["label"]].append(r)
    random.seed(7)
    for lab, items in sorted(by.items()):
        for r in random.sample(items, min(args.sample, len(items))):
            print(f"\n--- label={lab}  {r['arm']}/{r['kind']}/{r['id']}  "
                  f"(judge said: {r['why']})")
            print(f"    Q: {r['q'][:110]}")
            print(f"    A: {r['response'][:420].replace(chr(10), ' ')}")

    out = pathlib.Path(args.inp).with_suffix(".validated.json")
    out.write_text(json.dumps(rows, indent=2))
    print(f"\nsaved with judge2 labels: {out}")


if __name__ == "__main__":
    main()
