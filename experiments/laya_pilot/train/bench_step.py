"""How fast is one training step on this M1, by window size and by whether the
encoder is trainable? Decides whether the 2,358-case synthetic run is feasible here."""
import os, json, time, torch, numpy as np
from safetensors.torch import load_file
from transformers import AutoTokenizer
from huggingface_hub import snapshot_download
from laya.agent import _fix_tokenizer_config
from laya.common import build_model

DEV = torch.device("mps")
md = snapshot_download("convaiinnovations/laya", allow_patterns=["typed-decisions/*"])
md = os.path.join(md, "typed-decisions"); _fix_tokenizer_config(md)
tok = AutoTokenizer.from_pretrained(os.path.join(md, "tokenizer"))
cfg = json.load(open(os.path.join(md, "rl_agent_config.json")))
W = load_file(os.path.join(md, "model.safetensors"))

items = torch.load("train/items.pt", weights_only=False)
for freeze in (False, True):
    m = build_model(cfg, encoder_dir=os.path.join(md, "encoder"))
    m.load_state_dict(W, strict=True)
    if freeze:
        for n, p in m.named_parameters():
            if "encoder." in n: p.requires_grad_(False)
    else:
        m.encoder.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        m.head_checkpointing = True
    m.to(DEV); m.train()
    ps = [p for p in m.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(ps, lr=1e-4)
    for win in (1200, 5000):
        sel = [i for i in items if i["window_chars"] == win][:6]
        ts = []
        for it in sel:
            ids = torch.tensor([it["ids"]]).to(DEV); att = torch.ones_like(ids).to(DEV)
            mp = torch.tensor([it["markers"]]).to(DEV)
            mm = torch.ones((1, len(it["markers"])), dtype=torch.bool).to(DEV)
            qt = torch.tensor([it["qtype"]]).to(DEV)
            tg = torch.tensor([it["target"]]).to(DEV)
            t0 = time.perf_counter()
            lg, act = m(ids, att, mp, mm, qt)
            loss = -(tg * torch.log_softmax(lg.float(), -1)).sum(-1).mean() + 0.0*act.sum()
            loss.backward(); opt.step(); opt.zero_grad(set_to_none=True)
            torch.mps.synchronize()
            ts.append(time.perf_counter() - t0)
        print(f"  freeze_encoder={freeze!s:5s} window={win:5d}  tokens={len(sel[0]['ids']):5d}  "
              f"median step {np.median(ts[1:]):.2f}s", flush=True)
    del m, opt; torch.mps.empty_cache()
