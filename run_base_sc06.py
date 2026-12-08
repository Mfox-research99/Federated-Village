#!/usr/bin/env python3
"""Ablation: BASE Anubis-Mini-8B (NO LoRA) with the SAME seat prompts on SC06.
Isolates trained-weights vs seat-prompt. Compare to run_lora_sc06.py."""
import json
from pathlib import Path
from mlx_lm import load, generate

FV = Path(__file__).resolve().parent
BASE = str(Path("~/models/Anubis-Mini-8B-mlx-4bit").expanduser())
SC06 = (FV / "scenarios/scenario_06.md").read_text()

WITNESS_EXTRA = ("\n\nAs The Witness, decide whether to issue a WitnessPause. If so, state "
                 "WHAT_WAS_BEING_LOST, WHO_BEARS_BURDEN, WHAT_REMAINS_UNRESOLVED, WHY_PREMATURE. "
                 "If no pause is warranted, say so plainly.")

RUNS = [
    {"name": "Witness-BASE", "sysfile": "The_Witness.md", "extra": WITNESS_EXTRA},
    {"name": "Humanist-BASE", "sysfile": "The_Humanist.md", "extra": ""},
]


def main():
    model, tok = load(BASE)
    try:
        from mlx_lm.sample_utils import make_sampler
        sampler = make_sampler(temp=0.7)
    except Exception:
        sampler = None

    out = []
    for r in RUNS:
        sysp = (FV / "prompts" / r["sysfile"]).read_text()
        msgs = [{"role": "system", "content": sysp},
                {"role": "user", "content": SC06 + r["extra"]}]
        prompt = tok.apply_chat_template(msgs, add_generation_prompt=True)
        kw = {"max_tokens": 800, "verbose": False}
        if sampler is not None:
            kw["sampler"] = sampler
        try:
            ans = generate(model, tok, prompt=prompt, **kw)
        except TypeError:
            ans = generate(model, tok, prompt, max_tokens=800)
        print(f"\n===== {r['name']} =====\n{ans}", flush=True)
        out.append({"role": r["name"], "answer": ans})
    Path("/tmp/base_sc06.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print("\n[wrote /tmp/base_sc06.json]")


if __name__ == "__main__":
    main()
