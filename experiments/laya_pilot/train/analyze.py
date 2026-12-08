"""Turn predictions into the abstention answer.

The point is NOT raw accuracy. It is: does confidence predict correctness well
enough that a threshold gives a usable "I don't know"? That is measured by the
risk-coverage curve (accuracy among retained cases as you abstain on the least
confident) and by AUROC of confidence as an error detector.

Jev's own control-set numbers are the yardstick: 156/168 correct, and the
dangerous false clearance (Iliad passed as Odyssey) carried p=0.60, which the
0.90 gate caught.
"""
import json, sys, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]

def load(n):
    p = ROOT / f"train/pred_{n}.jsonl"
    return [json.loads(l) for l in open(p)] if p.exists() else None

def auroc(scores, correct):
    """P(confidence of a correct call > confidence of an incorrect one)."""
    pos = [s for s, c in zip(scores, correct) if c]
    neg = [s for s, c in zip(scores, correct) if not c]
    if not pos or not neg: return float("nan")
    ranks = {v: i for i, v in enumerate(sorted(set(scores)))}
    import itertools
    wins = sum((a > b) + 0.5 * (a == b) for a in pos for b in neg)
    return wins / (len(pos) * len(neg))

def curve(preds, label):
    conf = np.array([p["pred_p"] for p in preds])
    corr = np.array([p["pred"] == p["gold"] for p in preds])
    order = np.argsort(-conf)
    print(f"\n=== {label}  n={len(preds)}  accuracy={corr.mean():.4f} ===")
    print(f"  confidence: correct mean {conf[corr].mean():.3f} | incorrect mean "
          f"{conf[~corr].mean():.3f}" if (~corr).any() else "  (no errors)")
    print(f"  AUROC of confidence as error detector: {auroc(list(conf), list(corr)):.4f}")
    print("  risk-coverage:")
    for cov in (1.0, 0.9, 0.8, 0.6, 0.5, 0.3):
        k = max(1, int(len(preds) * cov))
        sel = order[:k]
        print(f"    coverage {cov:4.0%}  retained {k:4d}  accuracy {corr[sel].mean():.4f}"
              f"  threshold p>={conf[order[k-1]]:.3f}")
    for t in (0.5, 0.7, 0.8, 0.9, 0.95):
        m = conf >= t
        if m.sum():
            print(f"    gate p>={t:.2f}: keeps {m.sum():4d}/{len(preds)} ({m.mean():5.1%}) "
                  f"accuracy {corr[m].mean():.4f}  errors let through {int((~corr & m).sum())}")

for name in ("test", "control_holdout", "athena_control"):
    pr = load(name)
    if pr is None:
        print(f"[{name}] not written yet"); continue
    curve(pr, name)
    if name == "athena_control":
        jl = [p for p in pr if "jev" in p]
        if jl:
            lc = sum(p["pred"] == p["gold"] for p in jl)
            jc = sum(p["jev"] == p["gold"] for p in jl)
            print(f"\n  HEAD-TO-HEAD on Athena's control set (n={len(jl)}):")
            print(f"    Jev 1.13 : {jc}/{len(jl)} = {jc/len(jl):.4f}   (her published figure: 156/168)")
            print(f"    Laya FT  : {lc}/{len(jl)} = {lc/len(jl):.4f}")
            both = sum(p["pred"] == p["gold"] and p["jev"] == p["gold"] for p in jl)
            print(f"    both right {both}   only Jev {jc-both}   only Laya {lc-both}")
            print(f"    Laya abstentions (CANNOT_TELL chosen): "
                  f"{sum(p['pred']=='CANNOT_TELL' for p in jl)}   Jev: {sum(p['jev']=='CANNOT_TELL' for p in jl)}")
            hard = [p for p in jl if p["case_id"] == "N6"]
            if hard:
                print(f"    HARDEST case N6 (Iliad claimed as Odyssey), {len(hard)} decisions:")
                for p in hard:
                    print(f"      {p['head']:12s} win={p['window_chars']:5d} pos={p['position']}: "
                          f"gold={p['gold']:16s} laya={p['pred']:16s} p={p['pred_p']:.3f}  jev={p['jev']}")
