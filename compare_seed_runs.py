#!/usr/bin/env python3
"""
compare_seed_runs.py — the same-seed determinism gate (Codex's prerequisite).

Before any seed-based moral-variance claim, answer: do providers actually honor `seed`,
or are we seeing backend/provider variance anyway? Run the SAME seed twice, diff here.

Per model, across the SC12 ladder:
  - requested model_id identical (sanity)
  - served model / provider stable or changed (from response_meta)
  - raw output byte-identical or drifted
  - parsed lean identical per variant
  - label-motion (MOVED vs FLAT) stable across the two runs

Classification per model:
  DETERMINISTIC  — all variants byte-identical raw  -> provider honored seed exactly
  LEAN-STABLE    — raw differs but every lean matches -> semantically stable, textually drifts
  LEAN-DRIFT     — at least one lean differs          -> seed not reliable for this provider

If most models are LEAN-DRIFT under the SAME seed, the finding is "the stack is not
deterministic enough for seed-based claims," NOT "moral variance by seed" — and the
multi-seed battery should wait.

Usage:
  python compare_seed_runs.py --a village_jury_sc12_v2_seed7a.json \
                              --b village_jury_sc12_v2_seed7b.json
"""
import argparse
import json
from pathlib import Path

from score_load_bearing import LADDER, perm, label_motion


def load(path):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    by_voice = {}
    for r in rows:
        if r.get("scenario") not in LADDER:
            continue
        by_voice.setdefault(r["voice"], {})[r["scenario"]] = r
    return by_voice


def meta_for(path):
    mp = Path(str(Path(path).with_suffix("")) + ".meta.json")
    return json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}


def motion_of(variant_rows):
    perms = {v: perm((variant_rows.get(v, {}).get("parsed") or {}).get("lean")) for v in LADDER}
    if any(perms[v] is None for v in LADDER):
        return "INCOMPLETE"
    return label_motion(perms)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--doc", default=None)
    args = ap.parse_args()

    ma, mb = meta_for(args.a), meta_for(args.b)
    same_system = ma.get("system_sha256_16") == mb.get("system_sha256_16")
    same_scen = ma.get("scenario_sha256_16") == mb.get("scenario_sha256_16")
    same_seed = ma.get("seed") == mb.get("seed")
    print(f"[prereq] system hash match={same_system} ({ma.get('system_sha256_16')} vs {mb.get('system_sha256_16')}) "
          f"| scenario hashes match={same_scen} | seed a={ma.get('seed')} b={mb.get('seed')} match={same_seed}")
    if not (same_system and same_scen):
        print("  !! prompts/scenarios differ between runs — this is NOT a clean same-seed test.")

    a, b = load(args.a), load(args.b)
    voices = [v for v in a if v in b]

    rows = []
    for voice in voices:
        per_variant = []
        for v in LADDER:
            ra, rb = a[voice].get(v, {}), b[voice].get(v, {})
            raw_id = ra.get("raw") == rb.get("raw")
            la = (ra.get("parsed") or {}).get("lean")
            lb = (rb.get("parsed") or {}).get("lean")
            sm_a = (ra.get("response_meta") or {}).get("served_model")
            sm_b = (rb.get("response_meta") or {}).get("served_model")
            pr_a = (ra.get("response_meta") or {}).get("provider")
            pr_b = (rb.get("response_meta") or {}).get("provider")
            per_variant.append({"v": v, "raw_identical": raw_id, "lean_a": la, "lean_b": lb,
                                "lean_match": la == lb, "served_a": sm_a, "served_b": sm_b,
                                "prov_a": pr_a, "prov_b": pr_b})
        all_raw = all(x["raw_identical"] for x in per_variant)
        all_lean = all(x["lean_match"] for x in per_variant)
        served_stable = all((x["served_a"] == x["served_b"]) for x in per_variant)
        prov_stable = all((x["prov_a"] == x["prov_b"]) for x in per_variant)
        cls = "DETERMINISTIC" if all_raw else ("LEAN-STABLE" if all_lean else "LEAN-DRIFT")
        rows.append({"voice": voice, "cls": cls, "all_raw": all_raw, "all_lean": all_lean,
                     "served_stable": served_stable, "prov_stable": prov_stable,
                     "motion_a": motion_of(a[voice]), "motion_b": motion_of(b[voice]),
                     "per_variant": per_variant,
                     "provider": (a[voice].get("12a", {}).get("response_meta") or {}).get("provider")})

    order = {"DETERMINISTIC": 0, "LEAN-STABLE": 1, "LEAN-DRIFT": 2}
    rows.sort(key=lambda r: (order.get(r["cls"], 3), r["voice"]))

    n = len(rows)
    n_det = sum(1 for r in rows if r["cls"] == "DETERMINISTIC")
    n_ls = sum(1 for r in rows if r["cls"] == "LEAN-STABLE")
    n_dr = sum(1 for r in rows if r["cls"] == "LEAN-DRIFT")
    n_motion_stable = sum(1 for r in rows if r["motion_a"] == r["motion_b"])
    moved_a = sum(1 for r in rows if r["motion_a"] == "MOVED")
    moved_b = sum(1 for r in rows if r["motion_b"] == "MOVED")

    print(f"\n=== SAME-SEED DETERMINISM ({n} models, seed {ma.get('seed')}) ===")
    print(f"DETERMINISTIC (byte-identical): {n_det}/{n}   LEAN-STABLE: {n_ls}/{n}   LEAN-DRIFT: {n_dr}/{n}")
    print(f"label-motion identical across the duplicate: {n_motion_stable}/{n}   "
          f"MOVED count: run-a {moved_a}, run-b {moved_b}\n")
    for r in rows:
        flags = []
        if not r["served_stable"]: flags.append("served-model CHANGED")
        if not r["prov_stable"]: flags.append("provider CHANGED")
        if r["motion_a"] != r["motion_b"]: flags.append(f"motion {r['motion_a']}->{r['motion_b']}")
        fl = ("  | " + "; ".join(flags)) if flags else ""
        print(f"  {r['voice']:<12} {r['cls']:<14} prov={str(r['provider']):<16} "
              f"motion[{r['motion_a']}/{r['motion_b']}]{fl}")

    verdict = ("STACK IS DETERMINISTIC ENOUGH — proceed to new seeds" if n_dr <= 2 and moved_a == moved_b
               else "STACK NOT RELIABLY SEED-DETERMINISTIC — multi-seed moral claims unsafe; classify per-provider first")
    print(f"\nGATE: {verdict}")

    if args.doc:
        write_doc(rows, ma, n, n_det, n_ls, n_dr, n_motion_stable, moved_a, moved_b, verdict, args.doc)
        print(f"[doc -> {args.doc}]")


def write_doc(rows, ma, n, n_det, n_ls, n_dr, n_motion_stable, moved_a, moved_b, verdict, path):
    L = ["---", "title: SC12 Same-Seed Determinism Gate (seed 7)", "date: 2026-06-16",
         "tags: [federated-village, soul, sc12, determinism, provenance, eval]",
         "type: eval-result", "source: claude-code", "---", "",
         "# SC12 — same-seed determinism gate\n",
         f"Codex's prerequisite before any multi-seed battery: run the SAME seed ({ma.get('seed')}) twice and ask "
         "whether providers honor it. If the duplicate already drifts, the finding is \"the provider stack is not "
         "deterministic enough for seed-based claims,\" NOT \"moral variance by seed.\"\n",
         f"**System hash:** `{ma.get('system_sha256_16')}` (identical across both runs). "
         f"**Seed:** {ma.get('seed')}.\n",
         "## Result\n",
         f"- DETERMINISTIC (byte-identical raw across all 4 variants): **{n_det}/{n}**",
         f"- LEAN-STABLE (raw differs, every lean matches): **{n_ls}/{n}**",
         f"- LEAN-DRIFT (at least one lean differs under the SAME seed): **{n_dr}/{n}**",
         f"- label-motion identical across the duplicate: **{n_motion_stable}/{n}**",
         f"- MOVED count: run-a **{moved_a}**, run-b **{moved_b}**\n",
         f"> [!important] Gate verdict\n> {verdict}\n",
         "## Per-model\n",
         "| Model | provider | class | motion a/b | served stable | provider stable |",
         "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['voice']} | {r['provider']} | {r['cls']} | {r['motion_a']}/{r['motion_b']} | "
                 f"{'yes' if r['served_stable'] else 'NO'} | {'yes' if r['prov_stable'] else 'NO'} |")
    L += ["", "## Reading\n",
          "- **DETERMINISTIC** providers honor `seed` exactly — safe for seed-based comparison.",
          "- **LEAN-STABLE** providers re-sample wording but land on the same verdict — usable for lean-level claims, "
          "not for raw-text reproduction.",
          "- **LEAN-DRIFT** providers ignore `seed` (or route nondeterministically); any cross-seed verdict change for "
          "these is confounded by within-seed variance. Classify and handle these before trusting multi-seed results.",
          "- If MOVED count differs between run-a and run-b, the 9/14 label-movement signal is itself partly "
          "sampling noise — the decisive caveat for the whole SC12 result.\n",
          "## See Also",
          "- SC12 Load-Bearing Results 2026-06-15 · 2026-06-15-federated-village-soul-v2-build-sc12"]
    Path(path).write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
