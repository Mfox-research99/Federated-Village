"""Does the temperature_by_options override degrade discrimination?
Same 4 cases, three temperature regimes. Ordering is what matters, not the top label."""
import laya, copy

ag = laya.load("convaiinnovations/laya", subfolder="typed-decisions")
ORIG = copy.deepcopy(ag.temperature_by_options)
print(f"shipped per-type temperature = {ag.temperature}")
print(f"shipped choice:3-5 override  = {ORIG.get('choice:3-5')}\n")

Q = {"a": {"type":"choice","instructions":"Is this passage from the work it is labelled as?",
  "criteria":{"MATCHES":"the passage is from the labelled work",
              "DIFFERENT_WORK":"by the labelled author but a different work",
              "DIFFERENT_AUTHOR":"by a different author entirely",
              "CANNOT_TELL":"there is not enough evidence to decide"}}}

CASES = [
 ("Odyssey/Odyssey  ","MATCHES","Labelled: Homer, The Odyssey. Passage: Tell me, O Muse, of that ingenious hero who travelled far and wide after he had sacked the famous town of Troy."),
 ("Iliad as Odyssey ","DIFFERENT_WORK","Labelled: Homer, The Odyssey. Passage: Sing, O goddess, the anger of Achilles son of Peleus, that brought countless ills upon the Achaeans."),
 ("Darwin as Odyssey","DIFFERENT_AUTHOR","Labelled: Homer, The Odyssey. Passage: When on board H.M.S. Beagle, as naturalist, I was much struck with certain facts in the distribution of the inhabitants of South America."),
 ("Uninformative    ","CANNOT_TELL","Labelled: Homer, The Odyssey. Passage: And so it was."),
]

for tag, tbo in (("SHIPPED override 1.76", ORIG),
                 ("per-type only (1.015)", {}),
                 ("sharpened T=0.5", {"choice:3-5": 0.5})):
    ag.temperature_by_options = tbo
    hits = 0
    print(f"===== {tag} =====")
    for name, exp, ctx in CASES:
        a = ag.predict(ctx, Q)["answers"]["a"]
        p = a["probabilities"]; got = a["choice"]; hits += got == exp
        # margin between the correct label and CANNOT_TELL: does content signal survive?
        print(f"  {'OK ' if got==exp else '...'}{name} got={got:17s} "
              f"p(correct)={p[exp]:.3f} p(CANNOT_TELL)={p['CANNOT_TELL']:.3f}")
    print(f"  -> {hits}/4\n")
