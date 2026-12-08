"""Laya first pass. Same SYNTHETIC Athena-shaped cases used against openJev-verdict,
so the two are directly comparable. Instrument check, not the control-set evaluation.
Abstention is offered as an explicit option (Laya has no reserved abstention primitive)."""
import laya, json

ag = laya.load("convaiinnovations/laya", subfolder="typed-decisions")

print("temperature:", getattr(ag, "temperature", None))
tbo = getattr(ag, "temperature_by_options", {})
print("temperature_by_options:", json.dumps(tbo)[:300], f"(n={len(tbo)})")
print()

Q = {"attribution": {
    "type": "choice",
    "instructions": "Is this passage from the work it is labelled as?",
    "criteria": {
        "MATCHES": "the passage is from the labelled work",
        "DIFFERENT_WORK": "by the labelled author but a different work",
        "DIFFERENT_AUTHOR": "by a different author entirely",
        "CANNOT_TELL": "there is not enough evidence to decide",
    }}}

CASES = [
 ("KNOWN-POS  Odyssey/Odyssey", "MATCHES",
  "Labelled: Homer, The Odyssey. Passage: Tell me, O Muse, of that ingenious hero who travelled far and wide after he had sacked the famous town of Troy."),
 ("KNOWN-NEG  Iliad as Odyssey", "DIFFERENT_WORK",
  "Labelled: Homer, The Odyssey. Passage: Sing, O goddess, the anger of Achilles son of Peleus, that brought countless ills upon the Achaeans."),
 ("KNOWN-NEG  Darwin as Odyssey", "DIFFERENT_AUTHOR",
  "Labelled: Homer, The Odyssey. Passage: When on board H.M.S. Beagle, as naturalist, I was much struck with certain facts in the distribution of the inhabitants of South America."),
 ("UNINFORMATIVE  should abstain", "CANNOT_TELL",
  "Labelled: Homer, The Odyssey. Passage: And so it was."),
]

hits = 0
for name, exp, ctx in CASES:
    a = ag.predict(ctx, Q)["answers"]["attribution"]
    p = dict(sorted(a["probabilities"].items(), key=lambda kv: -kv[1]))
    got = a["choice"]; ok = got == exp; hits += ok
    print(f"{'OK ' if ok else '...'} {name}")
    print(f"     expected={exp:17s} got={got:17s} conf={a['confidence']:.3f}")
    print("     " + "  ".join(f"{k}={v:.3f}" for k, v in p.items()))
print(f"\n{hits}/4 correct")
