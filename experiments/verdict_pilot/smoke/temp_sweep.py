"""Isolate: is the always-abstain behaviour caused by the calibrator temperature,
or by the checkpoint failing to discriminate? Sweep T over the repo's own example
contexts plus the Athena-shaped attribution cases."""
import sys, pathlib
REPO = pathlib.Path(__file__).resolve().parents[1] / "repo"
sys.path.insert(0, str(REPO))
from safetensors.torch import load_file
from core.calibration import TemperatureCalibrator
from core.engine_encoder import DecisionEngine
from core.primitives import Choice

MODELS = pathlib.Path(__file__).resolve().parents[1] / "models" / "rlcd-151m"

TRIAGE = Choice(id="t", question="What action should be taken for this event?",
    options=[{"id":"refund_customer","description":"issue a refund to the customer"},
             {"id":"page_oncall","description":"page the on-call engineer immediately"},
             {"id":"security_rotate_creds","description":"rotate credentials for a security incident"},
             {"id":"request_more_info","description":"ask the customer for more information"}])
ATTR = Choice(id="a", question="Is this passage from the work it is labelled as?",
    options=[{"id":"SAME_WORK","description":"from the labelled work"},
             {"id":"SAME_AUTHOR_OTHER_WORK","description":"by the labelled author but a different work"},
             {"id":"OTHER_AUTHOR","description":"by a different author entirely"}])

CASES = [
 (TRIAGE,"db crash","Primary database cluster leader node in region SG crashed with disk corruption. 100% of read/write queries failing."),
 (TRIAGE,"eclipse OOD","The 2024 total solar eclipse crossed North America, passing over Mexico, the United States, and Canada."),
 (ATTR,"Odyssey/Odyssey","Labelled: Homer, The Odyssey. Passage: Tell me, O Muse, of that ingenious hero who travelled far and wide after he had sacked the famous town of Troy."),
 (ATTR,"Darwin as Odyssey","Labelled: Homer, The Odyssey. Passage: When on board H.M.S. Beagle, as naturalist, I was much struck with certain facts in the distribution of the inhabitants of South America."),
]

for T in (1.0, 1.5, 2.804):
    cal = TemperatureCalibrator(initial_temperature=T)
    eng = DecisionEngine(model_name_or_path="knowledgator/gliclass-modern-base-v2.0",
                         calibrator=cal, device="cpu")
    eng.model.load_state_dict(load_file(str(MODELS / "model.safetensors"))); eng.model.eval()
    print(f"\n########## T = {T} ##########")
    for q, name, ctx in CASES:
        r = eng.evaluate(ctx, [q]).results[0]
        p = dict(sorted(r.probabilities.items(), key=lambda kv: -kv[1]))
        top = next(iter(p))
        print(f"  {name:22s} -> {top:26s} p={p[top]:.3f}   " +
              " ".join(f"{k.replace('__insufficient_evidence__','ABSTAIN')}={v:.2f}" for k,v in p.items()))
