"""Tokenise the synthetic cases into Laya training items.
Same head instructions/criteria as Athena's Run 1, so the synthetic set, the
control set and the eventual deployment all speak one schema."""
import json, os, pathlib, torch
from transformers import AutoTokenizer
from huggingface_hub import snapshot_download
from laya.agent import _fix_tokenizer_config
from laya.common import build_sequence, render_options, QTYPES
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from data_guard import load_jsonl_with_text
# Fail closed before any model download: the public repo ships without the book text.
rows = load_jsonl_with_text(ROOT / "data/synthetic_cases.jsonl")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_items import TITLE_CRITERIA, AUTHOR_CRITERIA, PRE
HEADS = {
  "title_match": (PRE + "Considering state.claimed_title, does state.passage come from the "
                  "work that title names?", TITLE_CRITERIA, "expect_title"),
  "author_match": (PRE + "Considering state.claimed_author, does state.passage come from a "
                   "work by that author?", AUTHOR_CRITERIA, "expect_author"),
}
md = snapshot_download("convaiinnovations/laya", allow_patterns=["typed-decisions/*"])
md = os.path.join(md, "typed-decisions"); _fix_tokenizer_config(md)
tok = AutoTokenizer.from_pretrained(os.path.join(md, "tokenizer"))
cfg = json.load(open(os.path.join(md, "rl_agent_config.json")))

buckets, skipped = {}, 0
for r in rows:
    state = {"passage": r["passage"], "claimed_author": r["claimed_author"],
             "claimed_title": r["claimed_title"]}
    for head, (ins, crit, gt_key) in HEADS.items():
        keys = list(crit.keys()); gold = r[gt_key]
        seq, mk = build_sequence(tok, state, {"t":"choice","ins":ins,"crit":crit},
                                 cfg["max_len"], cfg["head_max_len"])
        if len(mk) != len(render_options({"t":"choice","crit":crit})):
            skipped += 1; continue
        buckets.setdefault(r["split"], []).append({
            "ids": seq, "markers": mk, "qtype": QTYPES["choice"],
            "target": [1.0 if k == gold else 0.0 for k in keys], "label": keys.index(gold),
            "keys": keys, "head": head, "gold": gold,
            "work_id": r["source_work_id"], "case_type": r["case_type"],
            "difficulty": r["difficulty"], "window_chars": r["window_chars"],
            "position": r["position"]})
for k, v in buckets.items():
    torch.save(v, ROOT / f"train/synth_{k}.pt")
    print(f"  {k:16s} {len(v):5d} items  {len({i['work_id'] for i in v}):3d} works")
print("skipped:", skipped)
