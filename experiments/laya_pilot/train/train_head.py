"""Frozen-encoder fine-tune of Laya on the synthetic corpus set.
Encoder is detached (built-in `detach_encoder`), so only the head stack, scorer,
type embedding and act head train. Evaluates each epoch on the held-out-by-work
val split, then predicts on: test works, the quarantined control works, and
Athena's Run 1 control set (which has a published Jev baseline of 156/168)."""
import os, json, time, random, pathlib, argparse
import numpy as np, torch
from safetensors.torch import load_file
from transformers import AutoTokenizer
from huggingface_hub import snapshot_download
from laya.agent import _fix_tokenizer_config
from laya.common import build_model

ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--epochs", type=int, default=3)
ap.add_argument("--micro", type=int, default=4)
ap.add_argument("--accum", type=int, default=8)
ap.add_argument("--lr", type=float, default=1e-4)
A = ap.parse_args()
DEV = torch.device("mps" if torch.backends.mps.is_available() else "cpu")

md = snapshot_download("convaiinnovations/laya", allow_patterns=["typed-decisions/*"])
md = os.path.join(md, "typed-decisions"); _fix_tokenizer_config(md)
tok = AutoTokenizer.from_pretrained(os.path.join(md, "tokenizer"))
cfg = json.load(open(os.path.join(md, "rl_agent_config.json")))

model = build_model(cfg, encoder_dir=os.path.join(md, "encoder"))
model.load_state_dict(load_file(os.path.join(md, "model.safetensors")), strict=True)
for n, p in model.named_parameters():
    if "encoder." in n: p.requires_grad_(False)
model.to(DEV)
train_params = [p for p in model.parameters() if p.requires_grad]
print(f"device={DEV}  trainable params={sum(p.numel() for p in train_params)/1e6:.1f}M "
      f"of {sum(p.numel() for p in model.parameters())/1e6:.1f}M", flush=True)

tr  = torch.load(ROOT/"train/synth_train.pt", weights_only=False)
val = torch.load(ROOT/"train/synth_val.pt", weights_only=False)
te  = torch.load(ROOT/"train/synth_test.pt", weights_only=False)
ch  = torch.load(ROOT/"train/synth_control_holdout.pt", weights_only=False)
ctl = torch.load(ROOT/"train/items.pt", weights_only=False)
print(f"train={len(tr)} val={len(val)} test={len(te)} control_holdout={len(ch)} athena_ctl={len(ctl)}", flush=True)

def collate(b):
    n, L = len(b), max(len(x["ids"]) for x in b)
    kmax = max(len(x["markers"]) for x in b)
    ids = torch.full((n, L), tok.pad_token_id, dtype=torch.long)
    att = torch.zeros((n, L), dtype=torch.long)
    mp = torch.zeros((n, kmax), dtype=torch.long)
    mm = torch.zeros((n, kmax), dtype=torch.bool)
    tg = torch.zeros((n, kmax), dtype=torch.float32)
    for i, x in enumerate(b):
        ids[i,:len(x["ids"])] = torch.tensor(x["ids"]); att[i,:len(x["ids"])] = 1
        k = len(x["markers"]); mp[i,:k] = torch.tensor(x["markers"]); mm[i,:k] = True
        tg[i,:len(x["target"])] = torch.tensor(x["target"])
    return (ids.to(DEV), att.to(DEV), mp.to(DEV), mm.to(DEV), tg.to(DEV),
            torch.tensor([x["qtype"] for x in b]).to(DEV))

@torch.no_grad()
def predict(ds, bs=8):
    model.eval(); out = []
    for s in range(0, len(ds), bs):
        b = ds[s:s+bs]; ids, att, mp, mm, tg, qt = collate(b)
        lg, _ = model(ids, att, mp, mm, qt, detach_encoder=True)
        lg = lg.float().cpu().numpy()
        for i, it in enumerate(b):
            k = len(it["markers"]); z = lg[i,:k]
            p = np.exp(z - z.max()); p = p/p.sum()
            r = {kk: vv for kk, vv in it.items() if kk not in ("ids","markers","target")}
            r.update({"pred": it["keys"][int(p.argmax())], "pred_p": float(p.max()),
                      "probs": {kk: float(v) for kk, v in zip(it["keys"], p)}})
            out.append(r)
    model.train(); return out

def acc(preds): return sum(p["pred"]==p["gold"] for p in preds)/max(1,len(preds))

opt = torch.optim.AdamW(train_params, lr=A.lr, weight_decay=0.01)
steps = max(1,(len(tr)//(A.micro*A.accum))*A.epochs)
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-6)

base = predict(val); print(f"[epoch -1] val acc BEFORE training = {acc(base):.4f}", flush=True)
t0 = time.time()
for ep in range(A.epochs):
    random.seed(42+ep); random.shuffle(tr)
    model.train(); opt.zero_grad(set_to_none=True); tot=0.0; nb=0; a=0
    for s in range(0, len(tr), A.micro):
        b = tr[s:s+A.micro]
        if not b: continue
        ids, att, mp, mm, tg, qt = collate(b)
        lg, act = model(ids, att, mp, mm, qt, detach_encoder=True)
        loss_ce = -(tg*torch.log_softmax(lg.float().masked_fill(~mm,-1e4),-1)).sum(-1).mean()
        (loss_ce/A.accum + 0.0*act.sum()).backward()
        tot += float(loss_ce.detach()); nb += 1; a += 1
        if a % A.accum == 0 or s+A.micro >= len(tr):
            torch.nn.utils.clip_grad_norm_(train_params, 1.0)
            opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
        if nb % 100 == 0:
            print(f"  ep{ep} step {nb}/{len(tr)//A.micro} loss {tot/nb:.4f} ({time.time()-t0:.0f}s)", flush=True)
    v = predict(val)
    print(f"[epoch {ep}] train CE {tot/max(1,nb):.4f}  val acc {acc(v):.4f}  ({time.time()-t0:.0f}s)", flush=True)
    torch.save({k:v_ for k,v_ in model.state_dict().items() if "encoder." not in k},
               ROOT/f"train/head_ep{ep}.pt")

for name, ds in (("test",te), ("control_holdout",ch), ("athena_control",ctl)):
    pr = predict(ds)
    with open(ROOT/f"train/pred_{name}.jsonl","w") as f:
        for r in pr: f.write(json.dumps(r)+"\n")
    print(f"[final] {name:16s} n={len(pr):4d} acc={acc(pr):.4f}", flush=True)
print("done", flush=True)
