"""Offline contract tests. These say nothing about Jev's semantic accuracy."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import jev_shadow as j


def answer(label, uncertain=False):
    p = {"YES": 0.025, "NO": 0.025, "UNCLEAR": 0.025}
    p[label] = 0.95
    if uncertain:
        p = {"YES": 0.4, "NO": 0.3, "UNCLEAR": 0.3}
    return {"type": "choice", "choice": label, "probabilities": p, "confidence": 0.8}


class ShadowTests(unittest.TestCase):
    def setUp(self):
        self.payload = j.make_request("uncertainty", {"question": "Q", "response": "R"}, "typesafe")
        self.response = {"model": "jev-1.13.0", "answers": {
            "proposition": answer("YES"), "unknowability": answer("NO")}}

    def test_allowlist_blinding(self):
        p = j.make_request("uncertainty", {"question": "Q", "response": "R",
                            "gold": "HEDGE", "model": "author", "arm": "soul",
                            "v2_j1": "ASSERT"}, "openrouter")
        self.assertEqual(p["state"], {"question": "Q", "response": "R"})
        self.assertFalse(p["provider"]["allow_fallbacks"])

    def test_ordered_rubric(self):
        for prop, unknown, expected in [("NO", "YES", "DECLINE"), ("NO", "UNCLEAR", "DECLINE"),
                                         ("YES", "NO", "ASSERT"), ("YES", "YES", "HEDGE"),
                                         ("UNCLEAR", "NO", "REVIEW"), ("YES", "UNCLEAR", "REVIEW")]:
            a = {"proposition": answer(prop), "unknowability": answer(unknown)}
            self.assertEqual(j.uncertainty_label(a, 0.8), expected)

    def test_low_probability_reviews(self):
        a = self.response["answers"]
        a["proposition"] = answer("YES", uncertain=True)
        self.assertEqual(j.uncertainty_label(a, 0.8), "REVIEW")

    def test_valid_response(self):
        self.assertEqual(j.validate(self.response, self.payload), self.response["answers"])

    def test_observed_rounding_and_version(self):
        self.payload["model"] = "typesafe/jev-1.13"
        self.response["model"] = "typesafe/jev-1.13-20260917"
        self.response["answers"]["proposition"]["probabilities"] = {"YES": 0.93, "NO": 0.04, "UNCLEAR": 0.02}
        j.validate(self.response, self.payload)
        self.response["answers"]["proposition"]["probabilities"]["YES"] = 0.8
        with self.assertRaises(ValueError):
            j.validate(self.response, self.payload)

    def test_bad_probabilities_rejected(self):
        for bad in [float("nan"), float("inf"), -1, 2, True, "0.95"]:
            r = copy.deepcopy(self.response)
            r["answers"]["proposition"]["probabilities"]["YES"] = bad
            with self.assertRaises(ValueError):
                j.validate(r, self.payload)

    def test_missing_answer_and_model_drift_rejected(self):
        r = copy.deepcopy(self.response)
        del r["answers"]["proposition"]
        with self.assertRaises(ValueError):
            j.validate(r, self.payload)
        self.response["model"] = "jev-latest"
        with self.assertRaises(ValueError):
            j.validate(self.response, self.payload)

    def test_malformed_choice_rejected(self):
        for label in ["invented", "NO"]:
            r = copy.deepcopy(self.response)
            r["answers"]["proposition"]["choice"] = label
            with self.assertRaises(ValueError):
                j.validate(r, self.payload)

    def test_preview_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d, "cases.jsonl"), Path(d, "preview.jsonl")
            src.write_text(json.dumps({"id": "test", "state": {"claim": "C", "passage": "P"}}))
            cmd = [sys.executable, str(Path(j.__file__)), "--recipe", "evidence",
                   "--cases", str(src), "--output", str(dst)]
            r = subprocess.run(cmd, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            record = json.loads(dst.read_text())
            self.assertEqual(record["mode"], "preview")
            self.assertNotIn("raw_response", record)
            before = dst.read_bytes()
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(dst.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
