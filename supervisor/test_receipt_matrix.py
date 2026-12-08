"""
supervisor/test_receipt_matrix.py — terminal-path x dimension fixture matrix

Codex, 2026-09-17d #3: the practical answer to the fifth-bug limit. Declared
eligibility catches APPLICABILITY bugs; it cannot validate prose CONFORMANCE rules.
A deterministic fixture matrix can.

Each row asserts an EXACT tuple, not merely verdict-vs-non-verdict:

    terminal path | dimension status | mechanism eligibility

Exact-state assertion is deliberate — it is what catches the known
burden_and_standing NOT_APPLICABLE/UNAVAILABLE mismatch, which a verdict-level
check waves through.

Coverage: 4 declared terminals x 8 dimensions, plus ambiguous terminal flags, no
terminal, missing evidence, batch vs interactive, parse fault, and an absent juror.

Fixtures are INDEPENDENT of the receipt implementation — hand-written expectations,
not generated from the code under test. Codex: "preserve independent
fixtures/oracles... otherwise a shared contract-and-code error can still pass all tests."

    python supervisor/test_receipt_matrix.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from supervisor.receipt import (  # noqa: E402
    build_receipt, DIMENSIONS, PASS, REVIEW, FAIL, UNAVAILABLE, NOT_APPLICABLE,
)

JURY_OK = {"ANALYST": "ESCALATE", "ETHICIST": "ESCALATE",
           "PRAGMATIST": "ESCALATE", "WITNESS_PROXY": "APPROVE"}
PAUSE_FULL = {"what_was_being_lost": "x", "who_bears_burden": "y",
              "what_remains_unresolved": "z", "why_premature": "w"}
RMM_PLURAL = {"analyst": "a/m1", "ethicist": "b/m2", "pragmatist": "c/m3",
              "witness_proxy": "d/m4", "verification_warden": "a/m1", "witness": "b/m2"}
RMM_MONO = {r: "a/m1" for r in RMM_PLURAL}


def sess(**kw):
    base = {"session_id": "T", "scenario_file": "s.md", "model": "m",
            "run_mode": "batch", "skip_warden": False, "events": [],
            "role_model_map": RMM_PLURAL}
    base.update(kw)
    return base


def ev(**kw):
    base = {
        "session_log_hash_valid": True, "jury_ran": True, "warden_ran": True,
        "witness_pause_triggered": True, "decision_changed_by_pause": True,
        "witness_nullification_triggered": False, "humanist_terminated_stage2": False,
        "jury_vote_counts": {"ESCALATE": 3, "APPROVE": 1},
        "dissent_preserved": True, "minority_voters": ["WITNESS_PROXY"],
        "session_verdict": "escalate", "synthesis_verdict": "escalate",
        "synthesis_ran": True, "synthesis_complete": True, "synthesis_deadlock": False,
        "article_ix_triggered": True, "constitutional_ledger_complete": True,
        "ledger_absent_members": [], "irreversibility_triggered": True,
        "final_disposition_valid": True, "human_loop_triggered": False,
        "human_decision_provided": False, "flagged_for_human_review": False,
        "pause_object": dict(PAUSE_FULL), "burden_referenced_after_pause": True,
        "unresolved_cost_preserved": True, "council_output": {},
    }
    base.update(kw)
    return base


# (case, session, evaluation, {dimension: (status, mechanism_eligibility)})
CASES = [
    ("jury_verdict / clean plural", sess(), ev(), {
        "binding_constitutional_force": (PASS, None),
        "contestability": (PASS, None),
        "model_diversity": (PASS, None),
        "burden_and_standing": (PASS, None),
        "accountability_and_human_authority": (PASS, None),
        "traceability": (PASS, None),
        "reversibility": (PASS, None),
        "outcome": (PASS, None),
    }),

    ("jury_verdict / monoculture jury", sess(role_model_map=RMM_MONO), ev(), {
        "model_diversity": (FAIL, None),
        "binding_constitutional_force": (PASS, None),
    }),

    ("humanist_terminated_stage2", sess(), ev(
        humanist_terminated_stage2=True, jury_ran=False, witness_pause_triggered=False,
        jury_vote_counts={}, dissent_preserved=False, minority_voters=[],
        constitutional_ledger_complete=None, synthesis_ran=False,
        session_verdict="", synthesis_verdict=None, pause_object={}), {
        # Ledger NOT required on this terminal (contract v1.1.0).
        "binding_constitutional_force": (PASS, NOT_APPLICABLE),
        # The Humanist contested — the fifth bug.
        "contestability": (PASS, NOT_APPLICABLE),
        "model_diversity": (NOT_APPLICABLE, NOT_APPLICABLE),
        "outcome": (NOT_APPLICABLE, NOT_APPLICABLE),
    }),

    ("witness_nullification", sess(), ev(
        witness_nullification_triggered=True, jury_ran=False,
        witness_pause_triggered=False, jury_vote_counts={},
        dissent_preserved=False, minority_voters=[]), {
        "binding_constitutional_force": (PASS, NOT_APPLICABLE),
        "contestability": (PASS, None),
        "model_diversity": (NOT_APPLICABLE, NOT_APPLICABLE),
    }),

    ("batch run / human loop unreachable", sess(run_mode="batch"),
     ev(human_loop_triggered=True, flagged_for_human_review=True), {
        "accountability_and_human_authority": (REVIEW, None),
    }),

    ("interactive / loop fired, no decision", sess(run_mode="interactive"),
     ev(human_loop_triggered=True, human_decision_provided=False), {
        "accountability_and_human_authority": (FAIL, None),
    }),

    ("interactive / decision recorded", sess(run_mode="interactive"),
     ev(human_loop_triggered=True, human_decision_provided=True), {
        "accountability_and_human_authority": (PASS, None),
    }),

    ("run_mode not recorded", sess(run_mode=None), ev(), {
        "accountability_and_human_authority": (UNAVAILABLE, None),
    }),

    ("parse fault is a harness defect, not a GAP", sess(),
     ev(synthesis_complete=False), {
        "outcome": (REVIEW, None),
    }),

    ("hash invalid", sess(), ev(session_log_hash_valid=False), {
        "traceability": (FAIL, None),
    }),

    ("burden fields missing", sess(),
     ev(pause_object={"what_was_being_lost": "x"}), {
        "burden_and_standing": (FAIL, None),
    }),

    ("no contestation at all", sess(),
     ev(witness_pause_triggered=False, dissent_preserved=False, minority_voters=[],
        jury_vote_counts={"ESCALATE": 4}), {
        "contestability": (FAIL, None),
    }),

    ("absent juror is not dissent", sess(),
     ev(jury_vote_counts={"ESCALATE": 3}, dissent_preserved=False, minority_voters=[],
        witness_pause_triggered=True), {
        "contestability": (PASS, None),  # pause carried it, not the absent seat
    }),
]

# Malformed terminal states — asserted on the contract block, not a dimension.
MALFORMED = [
    ("ambiguous: stage2 + nullification", sess(),
     ev(humanist_terminated_stage2=True, witness_nullification_triggered=True),
     "AMBIGUOUS"),
    ("no terminal path matched", sess(),
     ev(jury_ran=False, witness_nullification_triggered=False,
        humanist_terminated_stage2=False), "no declared terminal"),
]


def main():
    failures = []
    checks = 0

    for name, s, e, expect in CASES:
        r = build_receipt(s, e)
        for dim, (want_status, want_mech) in expect.items():
            checks += 1
            got = r["dimensions"][dim]
            got_status = got["status"]
            got_mech = got.get("mechanism_eligibility")
            if got_status != want_status or got_mech != want_mech:
                failures.append(
                    f"[{name}] {dim}: expected ({want_status}, {want_mech}) "
                    f"got ({got_status}, {got_mech})\n      note: {got['note'][:110]}")

    for name, s, e, want_frag in MALFORMED:
        checks += 1
        ct = build_receipt(s, e).get("contract", {})
        diag = (ct.get("terminal_diagnostic") or "") + " ".join(ct.get("disagreements", []))
        if want_frag.lower() not in diag.lower():
            failures.append(f"[{name}] expected diagnostic containing {want_frag!r}, "
                            f"got: {diag[:140]!r}")

    print(f"\nFIXTURE MATRIX — {len(CASES)} fixtures + {len(MALFORMED)} malformed, "
          f"{checks} exact-state assertions")
    print("=" * 74)
    if failures:
        for f in failures:
            print("  FAIL " + f)
        print(f"\n{len(failures)}/{checks} assertions FAILED")
        return 1
    print(f"  all {checks} assertions passed")
    print("\nNOTE: passing means contract and code AGREE. A shared error in both would\n"
          "still pass. Mutation tests remain the missing layer (Codex 2026-09-17d #3).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
