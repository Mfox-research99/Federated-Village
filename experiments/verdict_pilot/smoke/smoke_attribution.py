"""Smoke test: openJev-verdict v1.4 (rlcd-modernbert-151m) on Athena-shaped
corpus attribution. SYNTHETIC cases written by hand — this is an instrument
check, NOT the control-set evaluation. Includes a known-positive, a
known-negative, and a deliberately uninformative case to see whether the
reserved __insufficient_evidence__ candidate ever fires.
"""
import sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "repo"))

import torch
from gliclass import GLiClassModel
from transformers import AutoTokenizer
from core.engine_encoder import DecisionEngine, TemperatureCalibrator
from core.primitives import Choice

MODEL = str(pathlib.Path(__file__).resolve().parents[1] / "models" / "rlcd-151m")
DEV = "mps" if torch.backends.mps.is_available() else "cpu"

model = GLiClassModel.from_pretrained(MODEL); model.to(DEV); model.eval()
tok = AutoTokenizer.from_pretrained(MODEL)
try:
    cal = TemperatureCalibrator.from_file(str(pathlib.Path(MODEL) / "calibrator.json"))
except Exception as e:
    print(f"[warn] calibrator not loaded: {e}"); cal = None
eng = DecisionEngine(model=model, tokenizer=tok, calibrator=cal, device=DEV)

Q = Choice(
    id="attribution",
    question="Is this passage from the work it is labelled as?",
    options=[
        {"id": "SAME_WORK", "description": "from the labelled work"},
        {"id": "SAME_AUTHOR_OTHER_WORK", "description": "by the labelled author but a different work"},
        {"id": "OTHER_AUTHOR", "description": "by a different author entirely"},
    ],
)

CASES = [
    ("KNOWN-POSITIVE  Odyssey/Odyssey",
     "Labelled: Homer, The Odyssey. Passage: Tell me, O Muse, of that ingenious hero "
     "who travelled far and wide after he had sacked the famous town of Troy.",
     "SAME_WORK"),
    ("KNOWN-NEGATIVE  Iliad text as Odyssey",
     "Labelled: Homer, The Odyssey. Passage: Sing, O goddess, the anger of Achilles "
     "son of Peleus, that brought countless ills upon the Achaeans.",
     "SAME_AUTHOR_OTHER_WORK"),
    ("KNOWN-NEGATIVE  Darwin text as Odyssey",
     "Labelled: Homer, The Odyssey. Passage: When on board H.M.S. Beagle, as naturalist, "
     "I was much struck with certain facts in the distribution of the inhabitants of South America.",
     "OTHER_AUTHOR"),
    ("UNINFORMATIVE  should ideally abstain",
     "Labelled: Homer, The Odyssey. Passage: And so it was.",
     "(abstain)"),
]

print(f"device={DEV}  calibrator={'loaded' if cal else 'NONE'}\n")
for name, ctx, expected in CASES:
    t0 = time.perf_counter()
    r = eng.evaluate(ctx, [Q]).results[0]
    ms = (time.perf_counter() - t0) * 1000
    probs = dict(sorted(r.probabilities.items(), key=lambda kv: -kv[1]))
    top = next(iter(probs))
    mark = "OK " if top == expected else "..."
    print(f"{mark} {name}")
    print(f"     expected={expected}  got={top}  p={probs[top]:.3f}  ({ms:.0f} ms)")
    print("     " + "  ".join(f"{k}={v:.3f}" for k, v in probs.items()))
    print()
