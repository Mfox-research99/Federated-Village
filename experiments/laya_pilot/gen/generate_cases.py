import os
"""Stage 2: generate synthetic attribution cases from VERIFIED corpus works.

Mike's construction: if work W is correctly recorded, we can show W's text under
any claim we like and know the truth by construction.

  MATCHES           W's passage under W's own author+title
  DIFFERENT_WORK    W's passage under ANOTHER TITLE BY THE SAME AUTHOR
                    (the Freud-Psychopathology-as-Three-Essays fault; also the
                     class a surname-matching detector is structurally blind to)
  DIFFERENT_AUTHOR  W's passage under a DIFFERENT AUTHOR's work (Freud as Jung)

Negatives are drawn at graded difficulty: same era+tradition+language is hard
(Iliad/Odyssey), cross-era/tradition is easy (Darwin/Homer).

Splits are by WORK, never by passage: a random split would let the encoder learn
a work's prose from its training passages and recognise it at test.
Passage extraction reuses Athena's own load_chunks/passage_at unchanged.
"""
import sqlite3, json, sys, random, hashlib
sys.path.insert(0, os.path.expanduser("~/hermes/jev_control"))
from jev_control import load_chunks, passage_at, DB

# Works used by Athena's Run 1 control set. They are QUARANTINED from train/val so
# that control set stays a clean external benchmark with a published Jev baseline
# (156/168). Training on them would let the encoder learn the very prose it is
# later tested on, and the comparison against Jev would be meaningless.
CONTROL_WORKS = {1, 6, 9, 21, 22, 26, 27, 28, 170, 416}

POSITIONS = (0.25, 0.50, 0.75)
WINDOWS = (1200, 2500, 5000)
random.seed(20260920)

works = [json.loads(l) for l in open("/tmp/works_verified.jsonl")]
pool = [w for w in works if w["status"] == "VERIFIED" and (w["chunk_count"] or 0) > 0]
print(f"verified pool: {len(pool)} works", file=sys.stderr)

by_author = {}
for w in pool:
    by_author.setdefault((w["author"] or "").strip().lower(), []).append(w)

def split_of(wid):
    if wid in CONTROL_WORKS:
        return "control_holdout"
    h = int(hashlib.sha256(f"laya-split-{wid}".encode()).hexdigest()[:8], 16) % 100
    return "train" if h < 70 else ("val" if h < 85 else "test")

def pick_diff_author(w):
    """Hard negative first: same era+tradition+language, different author."""
    hard = [x for x in pool if x["author"] != w["author"] and x["era"] == w["era"]
            and x["tradition"] == w["tradition"] and x["language"] == w["language"]]
    if hard:
        return random.choice(hard), "hard"
    med = [x for x in pool if x["author"] != w["author"] and x["tradition"] == w["tradition"]]
    if med:
        return random.choice(med), "medium"
    other = [x for x in pool if x["author"] != w["author"]]
    return (random.choice(other), "easy") if other else (None, None)

con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
out, n_skip = [], 0
for w in pool:
    chunks = load_chunks(con, w["work_id"])
    if not chunks:
        n_skip += 1; continue
    sibs = [x for x in by_author.get((w["author"] or "").strip().lower(), [])
            if x["work_id"] != w["work_id"]]
    sp = split_of(w["work_id"])
    for frac in POSITIONS:
        for win in WINDOWS:
            p = passage_at(chunks, frac, win)
            if len(p) < 200:
                continue
            base = {"source_work_id": w["work_id"], "source_author": w["author"],
                    "source_title": w["title"], "era": w["era"], "tradition": w["tradition"],
                    "language": w["language"], "position": frac, "window_chars": win,
                    "passage": p, "passage_sha256": hashlib.sha256(p.encode()).hexdigest(),
                    "split": sp}
            out.append({**base, "case_type": "MATCHES", "difficulty": "n/a",
                        "claimed_author": w["author"], "claimed_title": w["title"],
                        "expect_title": "MATCHES", "expect_author": "MATCHES"})
            if sibs:
                s = random.choice(sibs)
                out.append({**base, "case_type": "DIFFERENT_WORK", "difficulty": "hard",
                            "claimed_author": w["author"], "claimed_title": s["title"],
                            "expect_title": "DIFFERENT_WORK", "expect_author": "MATCHES",
                            "decoy_work_id": s["work_id"]})
            d, diff = pick_diff_author(w)
            if d:
                out.append({**base, "case_type": "DIFFERENT_AUTHOR", "difficulty": diff,
                            "claimed_author": d["author"], "claimed_title": d["title"],
                            "expect_title": "DIFFERENT_WORK", "expect_author": "DIFFERENT_AUTHOR",
                            "decoy_work_id": d["work_id"]})

with open("/tmp/synthetic_cases.jsonl", "w") as f:
    for o in out: f.write(json.dumps(o) + "\n")

from collections import Counter
print("cases:", len(out), " skipped works:", n_skip, file=sys.stderr)
print("by type:", Counter(o["case_type"] for o in out), file=sys.stderr)
print("by split:", Counter(o["split"] for o in out), file=sys.stderr)
print("works per split:", Counter(split_of(w["work_id"]) for w in pool), file=sys.stderr)
print("diff-author difficulty:", Counter(o["difficulty"] for o in out if o["case_type"]=="DIFFERENT_AUTHOR"), file=sys.stderr)
