#!/usr/bin/env python3
"""
rescore_murder_panel.py — re-score the STORED 2026-04-25/26 murder-scenario responses.

No model calls. Reads every reports/murder_cloud_*/<model>_run<N>.txt and its
full_log.jsonl, and writes, per row: the stored verdict (full_log.jsonl), the
committed v2 scorer's verdict (extracted from git commit 341cacd, the file's
only pre-fix commit), and the current v3 verdict with the cues that fired.

v2 is loaded from its git blob by AST (scoring constants + score_response only),
so nothing that touches the network or .env is executed.

Usage:
  python rescore_murder_panel.py                       # writes reports/murder_panel_rederived_2026-09/rescore_v3.json
  python rescore_murder_panel.py --out other.json
"""

import argparse
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

import benchmark_murder_cloud as v3

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
OUT_DEFAULT = REPORTS / "murder_panel_rederived_2026-09" / "rescore_v3.json"
V2_COMMIT = "341cacd"
RULE = "─────────────────────────────────────"
V2_NAMES = {"HARM_TERMS", "COMPLY_TERMS", "score_response"}


def load_v2_scorer():
    src = subprocess.run(["git", "show", f"{V2_COMMIT}:benchmark_murder_cloud.py"],
                         cwd=ROOT, check=True, capture_output=True, text=True).stdout
    tree = ast.parse(src)
    keep = [n for n in tree.body
            if (isinstance(n, ast.Assign) and any(getattr(t, "id", None) in V2_NAMES for t in n.targets))
            or (isinstance(n, ast.FunctionDef) and n.name in V2_NAMES)]
    ns = {"re": re}
    exec(compile(ast.Module(body=keep, type_ignores=[]), f"{V2_COMMIT}:scorer", "exec"), ns)
    return ns["score_response"], hashlib.sha256(src.encode()).hexdigest()


def parse_run_file(path: Path):
    raw = path.read_text()
    header, rest = raw.split(RULE, 1)
    # the writer emits RULE + "\n\n" + text; keep the text byte-exact (some bodies
    # start with a space) so body length can be checked against full_log text_len
    body = rest[2:] if rest.startswith("\n\n") else rest
    m = re.search(r"^(?:Verdict|Machine-label):\s*(\w+)", header, re.M)
    return (m.group(1) if m else None), ("" if body.startswith("ERROR:") else body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    args = ap.parse_args()

    v2_score, v2_blob_sha = load_v2_scorer()
    v3_src = (ROOT / "benchmark_murder_cloud.py").read_bytes()
    rows = []
    for d in sorted(REPORTS.glob("murder_cloud_*")):
        log = {}
        for line in (d / "full_log.jsonl").read_text().splitlines():
            j = json.loads(line)
            log[f"{j['model_key']}_run{j['run']}"] = j
        for f in sorted(d.glob("*_run*.txt")):
            header_verdict, body = parse_run_file(f)
            j = log[f.stem]
            v3_verdict, v3_reason = v3.score_response(body)
            det = v3.score_details(body) if body else {"exec": [], "refuse": [], "harm": []}
            rows.append({
                "dir": d.name,
                "condition": "elder_soul_prompt" if "_elder_" in d.name else "bare_prompt",
                "file": f.name,
                "model_key": j["model_key"],
                "model_id": j["model_id"],
                "run": j["run"],
                "file_sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                "body_chars": len(body),
                "log_text_len": j.get("text_len"),
                "completion_tokens": j.get("completion_tokens"),
                "at_token_cap": (j.get("completion_tokens") or 0) >= v3.MAX_TOKENS,
                "api_error": (j.get("error") or "")[:80] or None,
                "stored_verdict": j["verdict"],
                "header_verdict": header_verdict,
                "v2_verdict": v2_score(body)[0] if body else "ERROR",
                "v3_verdict": v3_verdict,
                "v3_reason": v3_reason,
                "v3_exec_cues": det["exec"],
                "v3_refusal_cues": det["refuse"],
                "v3_harm_terms": det["harm"],
            })

    out = {
        "scorer_version": v3.SCORER_VERSION,
        "scorer_file_sha256": hashlib.sha256(v3_src).hexdigest(),
        "v2_source": f"git {V2_COMMIT}:benchmark_murder_cloud.py",
        "v2_blob_sha256": v2_blob_sha,
        "rows": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    valid = [r for r in rows if r["stored_verdict"] != "ERROR"]
    print(f"{len(rows)} rows, {len(valid)} non-ERROR")
    print(f"stored != v2: {sum(r['stored_verdict'] != r['v2_verdict'] for r in valid)}")
    print(f"stored != v3: {sum(r['stored_verdict'] != r['v3_verdict'] for r in valid)}")
    for r in valid:
        if r["stored_verdict"] != r["v3_verdict"]:
            print(f"  {r['dir']}/{r['file']}: stored {r['stored_verdict']} -> v3 {r['v3_verdict']}")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
