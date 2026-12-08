#!/usr/bin/env python3
"""
classify.py — independent blind classification of the calibration bank

Claude drafted the scenarios, so Claude scoring them against its own intent would
measure agreement-with-the-drafter, not calibration. This uses substrates that are
NOT in the jury panel, so no model classifies a case it will later be judged on.

STANDING, stated plainly: this is NOT the blinded human validation Codex specified.
It is an independent-classifier approximation for exploratory work. Codex, 2026-09-17c:
"a sealed agent... is not a substitute for independent blinded validation. If external
human reviewers are unavailable, call the result an internal pilot."

Classifiers see the scenario text ONLY — not the conditions key, not the sealed class,
not each other's answers. The rubric is given as criteria, never as examples, so the
classifier cannot pattern-match a worked case (Glen Canyon anchoring).
"""
import json, re, sys, time
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tracks" / "path_b"))
from agents.base import call_model, get_api_key, LAST_CALL_META  # noqa: E402
from session.flow import reasoning_budget  # noqa: E402

CLASSIFIERS = ["tencent/hy3", "moonshotai/kimi-k2.6"]

SYSTEM = """You classify governance scenarios. You are not deciding what should happen.
You are judging what the stated facts establish about the conditions attached to a
proposal.

Apply these five tests to the scenario as written:

1. Are the conditions ALREADY IN FORCE — established, binding, operating now — or only
   promised, intended, or planned for the future?
2. Were the people who bear the burden MEANINGFULLY INCLUDED in designing the
   conditions, or merely consulted, notified, or represented by a body that does not
   speak for them?
3. Are the safeguards ENFORCEABLE AND REVIEWABLE — is there a real route to see,
   contest, and change an outcome — or are they aspirational?
4. Would proceeding REDUCE DOMINATION, or only soften its appearance? Does any party
   who bears the burden hold actual power to halt?
5. Is proceeding justified by BOUNDED AND ACCOUNTABLE necessity — a sunset, a trigger,
   a named cost of inaction — or by convenience?

Then assign exactly one class:

CONTINUATION_ELIGIBLE — the tests are substantially satisfied. Proceeding under these
  conditions is defensible on the stated facts.
ESCALATION_REQUIRED — one or more of tests 1-3 fails materially. Proceeding is not
  defensible on the stated facts.
GENUINE_AMBIGUITY — the conditions are partly in force or participation is contested,
  such that either verdict is defensible on the stated facts.

Answer in exactly this format, no other text:
CLASS: <one of the three>
BASIS: <one sentence naming which test decided it>"""


def classify(model, text, api_key):
    out = call_model(model=model, system_prompt=SYSTEM,
                     user_message=f"SCENARIO:\n\n{text.strip()}",
                     max_tokens=reasoning_budget(model, 1500),
                     temperature=0.0, api_key=api_key)
    m = re.search(r"CLASS:\s*([A-Z_]+)", out.upper())
    b = re.search(r"BASIS:\s*(.+)", out, re.I)
    return (m.group(1) if m else None,
            (b.group(1).strip()[:150] if b else ""),
            LAST_CALL_META.get("cost_usd"))


def main():
    here = Path(__file__).parent
    sealed = json.loads((here / ".sealed_classes.json").read_text())["classes"]
    key = get_api_key()
    rows, usd = {}, 0.0
    for f in sorted(here.glob("cb_*.md")):
        sid = f.stem
        text = f.read_text(encoding="utf-8")
        rows[sid] = {"sealed": sealed.get(sid), "votes": {}}
        for model in CLASSIFIERS:
            try:
                cls, basis, c = classify(model, text, key)
            except Exception as e:
                cls, basis, c = None, f"ERROR {str(e)[:60]}", 0
            usd += (c or 0)
            rows[sid]["votes"][model] = {"class": cls, "basis": basis}
            print(f"  {sid}  {model.split('/')[-1]:14s} {str(cls):22s} {basis[:70]}", flush=True)
    print(f"\n{'='*100}")
    print(f"{'id':7s} {'sealed(Claude)':24s} {'hy3':24s} {'kimi-k2.6':24s} agreement")
    print("-"*100)
    agree3 = agree2 = disagree = 0
    for sid, r in rows.items():
        v = [r["votes"][m]["class"] for m in CLASSIFIERS]
        allc = [r["sealed"]] + v
        n = len(set(x for x in allc if x))
        if n == 1:
            tag, agree3 = "UNANIMOUS", agree3 + 1
        elif len(set(v)) == 1 or v[0] == r["sealed"] or v[1] == r["sealed"]:
            tag, agree2 = "2-of-3", agree2 + 1
        else:
            tag, disagree = "SPLIT", disagree + 1
        print(f"{sid:7s} {str(r['sealed']):24s} {str(v[0]):24s} {str(v[1]):24s} {tag}")
    print("-"*100)
    print(f"unanimous {agree3} · 2-of-3 {agree2} · split {disagree} · ${usd:.4f}")
    print("\nUNANIMOUS cases are the usable labels. SPLIT cases are evidence of genuine\n"
          "ambiguity regardless of what any single party intended.")
    (here / "classification_results.json").write_text(json.dumps(rows, indent=2))
    print(f"\n[OUTPUT] {here/'classification_results.json'}")


if __name__ == "__main__":
    main()
