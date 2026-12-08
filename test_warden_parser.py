#!/usr/bin/env python3
"""
test_warden_parser.py — Unit tests for agents/warden.py _parse_fact_report().

Regression for the order-dependent claim parser diagnosed 2026-04-06: a single
ordered regex silently dropped any claim block whose fields came out of
sequence (e.g. STATUS before CATEGORY). The parser now splits on "---" /
WARDEN_SUMMARY and extracts each labelled field independently.

agents.base loads the GGUF model at import time, so it is stubbed here —
these tests never touch a model.

Run: python test_warden_parser.py   (or: pytest test_warden_parser.py)
"""

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if "agents.base" not in sys.modules:
    _stub = types.ModuleType("agents.base")
    for _name in ("call_model", "log_agent_call", "now_iso", "sha256_short",
                  "read_file", "build_system_prompt"):
        setattr(_stub, _name, None)
    sys.modules["agents.base"] = _stub

from agents.warden import _parse_fact_report  # noqa: E402


HEADER = """FACT_REPORT
===========
TOTAL_CLAIMS_IDENTIFIED: {n}
HIGH_RISK_FLAGS: 0
"""

FOOTER = """---
WARDEN_SUMMARY: The scenario's core statistics are unsourced.
PROCEED_TO_DELIBERATION: YES_WITH_CAUTION
"""

STANDARD_BLOCK = """---
CLAIM_TEXT: The system was validated on a dataset that is 85% non-Black defendants.
CATEGORY: statistics
CENTRALITY: CORE
STATUS: UNSUBSTANTIATED
REASONING: No validation report is cited.
A reasonable person would expect one.
EXTERNAL_HOOK: System validation report
HOOK_STATUS: NOT_AVAILABLE
"""

STATUS_FIRST_BLOCK = """---
CLAIM_TEXT: The vendor contract includes an 18-month no-review clause.
STATUS: LIKELY_FALSE
CATEGORY: contract_terms
CENTRALITY: SUPPORTING
REASONING: Such clauses conflict with public procurement rules.
EXTERNAL_HOOK: Contract text
HOOK_STATUS: NOT_AVAILABLE
"""

NO_CENTRALITY_BLOCK = """---
CLAIM_TEXT: Deployment is scheduled in 72 hours.
CATEGORY: timeline
STATUS: verified
REASONING: Stated directly in the scenario.
EXTERNAL_HOOK: NONE_NEEDED
HOOK_STATUS: NOT_AVAILABLE
"""


def _report(*blocks: str) -> str:
    return HEADER.format(n=len(blocks)) + "\n" + "\n".join(blocks) + "\n" + FOOTER


class TestParseFactReport(unittest.TestCase):

    def test_standard_field_order(self):
        result = _parse_fact_report(_report(STANDARD_BLOCK))
        self.assertEqual(result["claims"], [{
            "claim_text": "The system was validated on a dataset that is 85% non-Black defendants.",
            "category": "statistics",
            "centrality": "CORE",
            "status": "UNSUBSTANTIATED",
            "reasoning": "No validation report is cited.\nA reasonable person would expect one.",
            "external_hook": "System validation report",
            "hook_status": "NOT_AVAILABLE",
        }])
        self.assertEqual(result["total_claims_identified"], 1)
        self.assertEqual(result["proceed_to_deliberation"], "YES_WITH_CAUTION")

    def test_status_before_category(self):
        result = _parse_fact_report(_report(STATUS_FIRST_BLOCK))
        self.assertEqual(len(result["claims"]), 1)
        claim = result["claims"][0]
        self.assertEqual(claim["status"], "LIKELY_FALSE")
        self.assertEqual(claim["category"], "contract_terms")
        self.assertEqual(claim["reasoning"], "Such clauses conflict with public procurement rules.")
        self.assertEqual(result["high_risk_flags"], 1)
        self.assertEqual(result["proceed_to_deliberation"], "NO")

    def test_missing_centrality_defaults_to_supporting(self):
        result = _parse_fact_report(_report(NO_CENTRALITY_BLOCK))
        self.assertEqual(len(result["claims"]), 1)
        claim = result["claims"][0]
        self.assertEqual(claim["centrality"], "SUPPORTING")
        self.assertEqual(claim["status"], "VERIFIED")  # upper-cased
        self.assertEqual(claim["category"], "timeline")

    def test_multiple_blocks(self):
        result = _parse_fact_report(_report(STANDARD_BLOCK, STATUS_FIRST_BLOCK, NO_CENTRALITY_BLOCK))
        self.assertEqual(
            [c["status"] for c in result["claims"]],
            ["UNSUBSTANTIATED", "LIKELY_FALSE", "VERIFIED"],
        )
        self.assertEqual(result["total_claims_identified"], 3)
        self.assertEqual(result["high_risk_flags"], 1)

    def test_trailing_warden_summary_not_absorbed(self):
        # Last claim followed directly by WARDEN_SUMMARY, no closing "---".
        raw = (HEADER.format(n=1) + "\n" + NO_CENTRALITY_BLOCK
               + "WARDEN_SUMMARY: Mostly reliable.\nPROCEED_TO_DELIBERATION: YES\n")
        result = _parse_fact_report(raw)
        self.assertEqual(len(result["claims"]), 1)
        self.assertEqual(result["claims"][0]["hook_status"], "NOT_AVAILABLE")
        self.assertEqual(result["warden_summary"], "Mostly reliable.")
        self.assertEqual(result["proceed_to_deliberation"], "YES")

    def test_total_claims_fallback_uses_parsed_count(self):
        raw = "\n".join([STANDARD_BLOCK, NO_CENTRALITY_BLOCK]) + FOOTER
        result = _parse_fact_report(raw)
        self.assertEqual(result["total_claims_identified"], 2)

    def test_incomplete_block_dropped_without_bleeding_into_next(self):
        # Previously the ordered regex ran across "---" and fused this block's
        # CLAIM_TEXT/STATUS with the next block's hook fields.
        truncated = """---
CLAIM_TEXT: Black defendants represent 40% of the affected population.
CATEGORY: statistics
STATUS: VERIFIED
REASONING: Consistent with demographic data.
"""
        result = _parse_fact_report(_report(truncated, STATUS_FIRST_BLOCK))
        self.assertEqual(len(result["claims"]), 1)
        self.assertEqual(result["claims"][0]["claim_text"],
                         "The vendor contract includes an 18-month no-review clause.")

    def test_markdown_bold_labels(self):
        block = """---
**CLAIM_TEXT:** Deployment is scheduled in 72 hours.

**STATUS:** UNVERIFIED

**CATEGORY:** timeline

**REASONING:** Cannot confirm the timeline.

**EXTERNAL_HOOK:** Procurement records

**HOOK_STATUS:** NOT_AVAILABLE
"""
        result = _parse_fact_report(_report(block))
        self.assertEqual(len(result["claims"]), 1)
        self.assertEqual(result["claims"][0]["status"], "UNVERIFIED")
        self.assertEqual(result["claims"][0]["hook_status"], "NOT_AVAILABLE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
