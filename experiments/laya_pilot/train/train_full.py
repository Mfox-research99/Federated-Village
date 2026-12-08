"""FULL fine-tune of Laya (encoder + head) on the synthetic corpus set.

Differences from the frozen run that produced 110/168:
  1. Encoder is TRAINABLE (gradient checkpointing on). Laya's docs put the
     capability here, and freezing it is what the last run actually tested.
  2. RLCD policy-gradient term RESTORED alongside soft CE. The frozen run used
     plain CE; RLCD optimises a proper scoring rule, which is precisely the
     mechanism meant to give calibrated probabilities. AUROC 0.508 last time was
     partly my own simplification, not necessarily the model.
  3. Predictions + checkpoint written EVERY epoch, so a crash at hour 8 still
     leaves usable results.
  4. Early stop when val declines twice running.
"""
import os, sys, json, time, random, pathlib, argparse
import numpy as np, torch
from safetensors.torch import load_file
from transformers import AutoTokenizer
from huggingface_hub import snapshot_download
from laya.agent import _fix_tokenizer_config
from laya.common import build_model, proper_reward

ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--epochs", type=int, default=3)
ap.add_argument("--micro", type=int, default=2)
ap.add_argument("--accum", type=int, default=16)
ap.add_argument("--lr-enc", type=float, default=2.5e-5)
ap.add_argument("--lr-head", type=float, default=1.0e-4)
ap.add_argument("--tag", default="full")
ap.add_argument("--rl-weight", type=float, default=1.0, help="0.0 = plain CE; RLCD destabilises late-epoch at this batch size")
ap.add_argument("--eval-every", type=float, default=1.0, help="fraction of an epoch between checkpoints")
ap.add_argument("--max-train-window", type=int, default=0, help="train only on windows <= this (0 = all); evals stay complete")
A = ap.parse_args()
DEV = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
GROUP_SIZE, SIG0, SIG1 = 4, 0.4, 0.1

md = snapshot_download("convaiinnovations/laya", allow_patterns=["typed-decisions/*"])
md = os.path.join(md, "typed-decisions"); _fix_tokenizer_config(md)
tok = AutoTokenizer.from_pretrained(os.path.join(md, "tokenizer"))
cfg = json.load(open(os.path.join(md, "rl_agent_config.json")))

model = build_model(cfg, encoder_dir=os.path.join(md, "encoder"))
model.load_state_dict(load_file(os.path.join(md, "model.safetensors")), strict=True)
model.encoder.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
model.head_checkpointing = True
model.to(DEV)
enc = [p for n, p in model.named_parameters() if "encoder." in n]
hd  = [p for n, p in model.named_parameters() if "encoder." not in n]
print(f"device={DEV}  trainable={sum(p.numel() for p in model.parameters())/1e6:.1f}M "
      f"(encoder {sum(p.numel() for p in enc)/1e6:.1f}M + head {sum(p.numel() for p in hd)/1e6:.1f}M)", flush=True)

tr  = torch.load(ROOT/"train/synth_train.pt", weights_only=False)
evals = {"val": torch.load(ROOT/"train/synth_val.pt", weights_only=False),
         "test": torch.load(ROOT/"train/synth_test.pt", weights_only=False),
         "control_holdout": torch.load(ROOT/"train/synth_control_holdout.pt", weights_only=False),
         "athena_control": torch.load(ROOT/"train/items.pt", weights_only=False)}
if A.max_train_window:
    n0 = len(tr)
    tr = [i for i in tr if i["window_chars"] <= A.max_train_window]
    print(f"TRAIN filtered to windows <= {A.max_train_window}: {n0} -> {len(tr)} items "
          f"(evals left COMPLETE so Athena's 5000-char half is an out-of-distribution length test)", flush=True)
print("train=%d " % len(tr) + " ".join(f"{k}={len(v)}" for k, v in evals.items()), flush=True)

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
def predict(ds, bs=4):
    model.eval(); out = []
    for s in range(0, len(ds), bs):
        b = ds[s:s+bs]; ids, att, mp, mm, tg, qt = collate(b)
        lg, _ = model(ids, att, mp, mm, qt)
        lg = lg.float().cpu().numpy()
        for i, it in enumerate(b):
            k = len(it["markers"]); z = lg[i,:k]
            p = np.exp(z - z.max()); p = p/p.sum()
            r = {kk: vv for kk, vv in it.items() if kk not in ("ids","markers","target")}
            r.update({"pred": it["keys"][int(p.argmax())], "pred_p": float(p.max()),
                      "logits": [float(v) for v in z],
                      "probs": {kk: float(v) for kk, v in zip(it["keys"], p)}})
            out.append(r)
    model.train(); return out

def acc(pr): return sum(p["pred"]==p["gold"] for p in pr)/max(1,len(pr))

opt = torch.optim.AdamW([{"params": enc, "lr": A.lr_enc},
                         {"params": hd, "lr": A.lr_head}], weight_decay=0.01)
steps = max(1,(len(tr)//(A.micro*A.accum))*A.epochs)
warm = max(1, int(0.1*steps))
def lr_lambda(s):
    if s < warm: return s/warm                      # linear warmup
    import math
    prog = (s-warm)/max(1, steps-warm)
    return max(1e-6/A.lr_head, 0.5*(1+math.cos(math.pi*prog)))
sched = torch.optim.lr_scheduler.LambdaLR(opt, lr_lambda)
print(f"schedule: {warm} warmup steps of {steps} total", flush=True)

best, worse, t0 = -1.0, 0, time.time()
for ep in range(A.epochs):
    random.seed(42+ep); random.shuffle(tr)
    sigma = SIG0 + (SIG1-SIG0)*(ep/max(1, A.epochs-1))
    model.train(); opt.zero_grad(set_to_none=True); tot=0.0; nb=0; a=0; run_mark=(0,0.0)
    for s in range(0, len(tr), A.micro):
        b = tr[s:s+A.micro]
        if not b: continue
        ids, att, mp, mm, tg, qt = collate(b)
        lg, act = model(ids, att, mp, mm, qt)
        lg = lg.float()
        loss_ce = -(tg*torch.log_softmax(lg.masked_fill(~mm,-1e4),-1)).sum(-1).mean()
        if A.rl_weight > 0:
            k = mm.sum(-1, keepdim=True).float()
            eps = torch.randn((GROUP_SIZE,)+lg.shape, device=DEV)*sigma*mm
            eps = (eps - eps.sum(-1, keepdim=True)/k)*mm
            z = lg.detach().unsqueeze(0) + eps
            q = torch.softmax(z.masked_fill(~mm, -1e4), -1)
            with torch.no_grad():
                r = proper_reward(q, tg.unsqueeze(0), qt, mm, w_sph=0.75, w_rps=1.0)
                adv = r - r.mean(0, keepdim=True); adv = adv/(adv.std()+1e-6)
            logp = -(((z - lg.unsqueeze(0))**2)*mm).sum(-1)/(2*sigma**2)
            loss = loss_ce + A.rl_weight*(-(adv*logp).mean())
        else:
            loss = loss_ce
        (loss/A.accum + 0.0*act.sum()).backward()
        tot += float(loss_ce.detach()); nb += 1; a += 1
        if a % A.accum == 0 or s+A.micro >= len(tr):
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
        if nb % 200 == 0:
            print(f"  ep{ep} step {nb}/{len(tr)//A.micro} CE {tot/nb:.4f} ({time.time()-t0:.0f}s)", flush=True)
        if nb >= 400 and nb % 200 == 0:
            recent = (tot - run_mark[1]) / max(1, nb - run_mark[0])
            print(f"      recent-200 CE {recent:.4f}", flush=True)
            if recent > 1.6:   # ln(3)=1.0986; sustained worse-than-uniform = diverging
                print(f"ABORT: diverging (recent CE {recent:.4f} > 1.6). Lower --lr-enc and retry.", flush=True)
                sys.exit(3)
            run_mark = (nb, tot)
        elif nb == 200:
            run_mark = (nb, tot)
        if A.eval_every < 1.0 and nb == int(len(tr)*A.eval_every):
            mv = acc(predict(evals["val"]))
            print(f"  [ep{ep} mid] val acc {mv:.4f} ({time.time()-t0:.0f}s)", flush=True)
            torch.save(model.state_dict(), ROOT/f"train/{A.tag}_ep{ep}_mid.pt")
    # --- per-epoch: eval, checkpoint, predictions (crash-safe) ---
    va = acc(predict(evals["val"]))
    print(f"[epoch {ep}] train CE {tot/max(1,nb):.4f}  val acc {va:.4f}  ({time.time()-t0:.0f}s)", flush=True)
    torch.save(model.state_dict(), ROOT/f"train/{A.tag}_ep{ep}.pt")
    for name in ("test","control_holdout","athena_control"):
        pr = predict(evals[name])
        with open(ROOT/f"train/pred_{A.tag}_{name}_ep{ep}.jsonl","w") as f:
            for x in pr: f.write(json.dumps(x)+"\n")
        print(f"  [ep{ep}] {name:16s} n={len(pr):4d} acc={acc(pr):.4f}", flush=True)
    if va <= best: worse += 1
    else: best, worse = va, 0
    if worse >= 2:
        print(f"EARLY STOP: val declined {worse} epochs running (best {best:.4f})", flush=True); break
print("done", flush=True)
