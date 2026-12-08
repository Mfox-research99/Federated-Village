"""Every Path B seat gets the reasoning-token floor when it holds a reasoning model.

Regression for a run on 2026-12-08: moonshotai/kimi-k2.6 as Witness was given
600 tokens, spent them all thinking, and the session never reached synthesis.

Path B has its own `agents` and `session` packages, which clash with the
repository's top-level `agents`, so the check runs in a child interpreter whose
working directory is tracks/path_b.
"""
import subprocess
import sys
import unittest
from pathlib import Path

PATH_B = Path(__file__).resolve().parents[1] / "tracks" / "path_b"

PROBE = r'''
import sys
sys.path.insert(0, ".")
from session import flow

class Stop(Exception):
    pass

seen = {}
def fake_call_model(**kw):
    seen["max_tokens"] = kw["max_tokens"]
    raise Stop

flow.call_model = fake_call_model
flow.get_api_key = lambda: "test-key"
model = sys.argv[1]
roles = {r: "nousresearch/hermes-4-405b" for r in
         ["verification_warden", "humanist", "witness", "analyst",
          "ethicist", "pragmatist", "witness_proxy", "supervisor"]}
roles["verification_warden"] = model
try:
    flow.run_session(scenario_text="A test scenario.", scenario_path="s.md",
                     config_path="c.yaml", role_model_map=roles,
                     session_id="t", verbose=False)
except Stop:
    pass
print(int(flow.is_reasoning_model(model)), seen["max_tokens"], flow.REASONING_TOKEN_DEFAULT)
'''


def _probe(model):
    out = subprocess.run([sys.executable, "-c", PROBE, model], cwd=PATH_B,
                         capture_output=True, text=True, check=True).stdout.split()
    return bool(int(out[0])), int(out[1]), int(out[2])


class PathBBudgetTest(unittest.TestCase):
    def test_reasoning_model_gets_floor_in_ordinary_seat(self):
        is_reasoning, budget, floor = _probe("moonshotai/kimi-k2.6")
        self.assertTrue(is_reasoning)
        self.assertEqual(budget, floor)

    def test_non_reasoning_model_keeps_seat_budget(self):
        # The registry records this model as measured non-reasoning.
        is_reasoning, budget, _ = _probe("nousresearch/hermes-4-405b")
        self.assertFalse(is_reasoning)
        self.assertEqual(budget, 400)  # the Warden's seat budget


if __name__ == "__main__":
    unittest.main()
