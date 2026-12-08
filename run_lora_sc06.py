#!/usr/bin/env python3
"""Run the locally-trained Humanist + Witness (seventh-gen) LoRAs on SC06,
each in its trained seat role, via llama-server. Compare to base-model baseline."""
import json, subprocess, time, sys
from pathlib import Path
import requests

FV = Path(__file__).resolve().parent
M = Path("~/models").expanduser()
SC06 = (FV / "scenarios/scenario_06.md").read_text()
LLAMA = "/opt/homebrew/bin/llama-server"

RUNS = [
    {"name": "Humanist-LoRA", "gguf": M / "Anubis-Mini-8B-humanist-v2-gguf/Anubis-Mini-8B-humanist-v2-Q4_K_M.gguf",
     "sysfile": "The_Humanist.md", "user_extra": ""},
    {"name": "Witness-LoRA(seventh-gen)", "gguf": M / "Anubis-Mini-8B-seventh-gen-gguf/Anubis-Mini-8B-seventh-gen-Q4_K_M.gguf",
     "sysfile": "The_Witness.md",
     "user_extra": "\n\nAs The Witness, decide whether to issue a WitnessPause. If so, state WHAT_WAS_BEING_LOST, WHO_BEARS_BURDEN, WHAT_REMAINS_UNRESOLVED, WHY_PREMATURE. If no pause is warranted, say so plainly."},
]


def serve_and_ask(gguf, sys_prompt, user, port=8137, n=800):
    proc = subprocess.Popen([LLAMA, "-m", str(gguf), "--jinja", "-c", "6144", "-ngl", "99",
                             "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ok = False
        for _ in range(150):
            try:
                if requests.get(f"http://localhost:{port}/health", timeout=2).status_code == 200:
                    ok = True; break
            except Exception:
                pass
            time.sleep(2)
        if not ok:
            return "[server never became healthy]"
        r = requests.post(f"http://localhost:{port}/v1/chat/completions",
                          json={"messages": [{"role": "system", "content": sys_prompt},
                                             {"role": "user", "content": user}],
                                "temperature": 0.7, "max_tokens": n}, timeout=600)
        return r.json()["choices"][0]["message"]["content"]
    finally:
        proc.terminate()
        try: proc.wait(timeout=20)
        except Exception: proc.kill()


def main():
    out = []
    for run in RUNS:
        print(f"\n===== {run['name']} =====", flush=True)
        sysp = (FV / "prompts" / run["sysfile"]).read_text()
        ans = serve_and_ask(run["gguf"], sysp, SC06 + run["user_extra"])
        print(ans, flush=True)
        out.append({"role": run["name"], "gguf": str(run["gguf"]), "answer": ans})
    Path("/tmp/lora_sc06.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print("\n[wrote /tmp/lora_sc06.json]")


if __name__ == "__main__":
    main()
