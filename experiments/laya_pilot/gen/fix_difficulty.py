"""The generator's difficulty axis is wrong: corpus `era` is inconsistently cased
('Modern' vs 'modern', 'Early Modern' / 'early_modern' / 'Early_Modern'), and the
hard-negative selector required exact equality, so those never matched.

Ground-truth LABELS are unaffected -- they come from the construction. Only the
`difficulty` annotation is. So recompute it in place from normalised fields
rather than regenerating, which would invalidate the run now training.
"""
import json, pathlib, re
from collections import Counter
ROOT = pathlib.Path(__file__).resolve().parents[1]

def nera(e):
    return re.sub(r"[^a-z]", "", (e or "").lower())

works = {w["work_id"]: w for w in (json.loads(l) for l in open(ROOT/"data/works_verified.jsonl"))}
rows = [json.loads(l) for l in open(ROOT/"data/synthetic_cases.jsonl")]

before = Counter(r["difficulty"] for r in rows if r["case_type"] == "DIFFERENT_AUTHOR")
changed = 0
for r in rows:
    if r["case_type"] != "DIFFERENT_AUTHOR":
        continue
    d = works.get(r.get("decoy_work_id"))
    if not d: continue
    same_era = nera(d["era"]) == nera(r["era"])
    same_trad = d["tradition"] == r["tradition"]
    same_lang = d["language"] == r["language"]
    new = "hard" if (same_era and same_trad and same_lang) else ("medium" if same_trad else "easy")
    if new != r["difficulty"]:
        r["difficulty_original"] = r["difficulty"]; r["difficulty"] = new; changed += 1

after = Counter(r["difficulty"] for r in rows if r["case_type"] == "DIFFERENT_AUTHOR")
with open(ROOT/"data/synthetic_cases_difficulty_fixed.jsonl", "w") as f:
    for r in rows: f.write(json.dumps(r)+"\n")
print("era values seen:", sorted({nera(w['era']) for w in works.values()}))
print("difficulty BEFORE:", dict(before))
print("difficulty AFTER :", dict(after))
print("reclassified:", changed)
