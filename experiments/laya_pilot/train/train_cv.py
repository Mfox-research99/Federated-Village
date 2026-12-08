"""Fine-tune Laya typed-decisions on Athena's control set with grouped CV.
Single device (MPS). Loss = RLCD policy gradient + soft CE, per the upstream
2xT4 recipe, minus DDP/fp16-scaler. Splits are by case_id (no passage leakage).
Emits out-of-fold predictions for every one of the 168 head-decisions."""
import os, sys, json, time, random, pathlib, argparse
import numpy as np, torch
from safetensors.torch import load_file
from transformers import AutoTokenizer
from huggingface_hub import snapshot_download
from laya.agent import _fix_tokenizer_config
from laya.common import build_model, proper_reward

ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--folds", type=int, default=7)
ap.add_argument("--only-fold", type=int, default=None)
ap.add_argument("--epochs", type=int, default=4)
ap.add_argument("--micro", type=int, default=4)
ap.add_argument("--accum", type=int, default=4)
ap.add_argument("--out", default="train/oof_predictions.jsonl")
A = ap.parse_args()

DEV = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
GROUP_SIZE, SIGMA_START, SIGMA_END = 4, 0.4, 0.1
LR_ENC, LR_HEAD = 2.5e-5, 1.0e-4

md = snapshot_download("convaiinnovations/laya", allow_patterns=["typed-decisions/*"])
md = os.path.join(md, "typed-decisions"); _fix_tokenizer_config(md)
tok = AutoTokenizer.from_pretrained(os.path.join(md, "tokenizer"))
BASE_CFG = json.load(open(os.path.join(md, "rl_agent_config.json")))
WEIGHTS = load_file(os.path.join(md, "model.safetensors"))

items = torch.load(ROOT / "train/items.pt", weights_only=False)
cases = sorted({i["case_id"] for i in items})
# stratify folds so each holds a mix of positive (P/E) and negative (N) cases
neg = [c for c in cases if c.startswith("N")]; pos = [c for c in cases if not c.startswith("N")]
folds = [[] for _ in range(A.folds)]
for j, c in enumerate(neg): folds[j % A.folds].append(c)
for j, c in enumerate(pos): folds[(j + 1) % A.folds].append(c)

def collate(batch):
    n, L = len(batch), max(len(b["ids"]) for b in batch)
    kmax = max(len(b["markers"]) for b in batch)
    ids = torch.full((n, L), tok.pad_token_id, dtype=torch.long)
    att = torch.zeros((n, L), dtype=torch.long)
    mpos = torch.zeros((n, kmax), dtype=torch.long)
    mmask = torch.zeros((n, kmax), dtype=torch.bool)
    tgt = torch.zeros((n, kmax), dtype=torch.float32)
    for i, b in enumerate(batch):
        ids[i, :len(b["ids"])] = torch.tensor(b["ids"]); att[i, :len(b["ids"])] = 1
        k = len(b["markers"]); mpos[i, :k] = torch.tensor(b["markers"]); mmask[i, :k] = True
        tgt[i, :len(b["target"])] = torch.tensor(b["target"])
    return {"input_ids": ids.to(DEV), "attention_mask": att.to(DEV), "marker_pos": mpos.to(DEV),
            "marker_mask": mmask.to(DEV), "target": tgt.to(DEV),
            "qtype": torch.tensor([b["qtype"] for b in batch]).to(DEV)}

oof = []
for fi, held in enumerate(folds):
    if A.only_fold is not None and fi != A.only_fold: continue
    tr = [i for i in items if i["case_id"] not in held]
    te = [i for i in items if i["case_id"] in held]
    print(f"\n===== fold {fi}  held-out cases {held}  train={len(tr)} test={len(te)} =====", flush=True)

    model = build_model(BASE_CFG, encoder_dir=os.path.join(md, "encoder"))
    model.load_state_dict(WEIGHTS, strict=True); model.to(DEV); model.train()
    enc = [p for n, p in model.named_parameters() if "encoder." in n]
    hd  = [p for n, p in model.named_parameters() if "encoder." not in n]
    opt = torch.optim.AdamW([{"params": enc, "lr": LR_ENC}, {"params": hd, "lr": LR_HEAD}], weight_decay=0.01)
    steps = max(1, (len(tr) // (A.micro * A.accum)) * A.epochs)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-6)

    t0 = time.time()
    for ep in range(A.epochs):
        random.seed(42 + ep); random.shuffle(tr)
        sigma = SIGMA_START + (SIGMA_END - SIGMA_START) * (ep / max(1, A.epochs - 1))
        opt.zero_grad(set_to_none=True); acc = 0; tot = 0.0; nb = 0
        for s in range(0, len(tr), A.micro):
            ch = tr[s:s + A.micro]
            if not ch: continue
            b = collate(ch)
            logits, act = model(b["input_ids"], b["attention_mask"], b["marker_pos"], b["marker_mask"], b["qtype"])
            logits = logits.float(); mask = b["marker_mask"]; tgtt = b["target"]
            k = mask.sum(-1, keepdim=True).float()
            eps = torch.randn((GROUP_SIZE,) + logits.shape, device=DEV) * sigma * mask
            eps = (eps - eps.sum(-1, keepdim=True) / k) * mask
            z = logits.detach().unsqueeze(0) + eps
            q = torch.softmax(z.masked_fill(~mask, -1e4), -1)
            with torch.no_grad():
                r = proper_reward(q, tgtt.unsqueeze(0), b["qtype"], mask, w_sph=0.75, w_rps=1.0)
                adv = r - r.mean(0, keepdim=True); adv = adv / (adv.std() + 1e-6)
            logp = -(((z - logits.unsqueeze(0)) ** 2) * mask).sum(-1) / (2 * sigma ** 2)
            loss_rl = -(adv * logp).mean()
            loss_ce = -(tgtt * torch.log_softmax(logits.masked_fill(~mask, -1e4), -1)).sum(-1).mean()
            loss = (loss_rl + loss_ce) / A.accum + 0.0 * act.sum()
            loss.backward(); acc += 1; tot += float(loss_ce); nb += 1
            if acc % A.accum == 0 or s + A.micro >= len(tr):
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
        print(f"  epoch {ep}  mean CE {tot/max(1,nb):.4f}  ({time.time()-t0:.0f}s)", flush=True)

    model.eval()
    with torch.no_grad():
        for s in range(0, len(te), 8):
            ch = te[s:s + 8]; b = collate(ch)
            lg, _ = model(b["input_ids"], b["attention_mask"], b["marker_pos"], b["marker_mask"], b["qtype"])
            lg = lg.float().cpu().numpy()
            for r_i, it in enumerate(ch):
                kk = len(it["markers"]); zz = lg[r_i, :kk]
                p = np.exp(zz - zz.max()); p = p / p.sum()
                oof.append({"case_id": it["case_id"], "head": it["head"], "fold": fi,
                            "window_chars": it["window_chars"], "position": it["position"],
                            "gold": it["gold"], "keys": it["keys"],
                            "laya": it["keys"][int(p.argmax())],
                            "laya_p": float(p.max()),
                            "probs": {k: float(v) for k, v in zip(it["keys"], p)},
                            "jev": it["jev"], "jev_p": it["jev_p"]})
    del model, opt
    torch.mps.empty_cache() if DEV.type == "mps" else None

with open(ROOT / A.out, "w") as f:
    for o in oof: f.write(json.dumps(o) + "\n")
print(f"\nwrote {len(oof)} out-of-fold predictions -> {A.out}")
