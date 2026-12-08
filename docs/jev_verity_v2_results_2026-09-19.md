# Jev: GHB extension results — 2026-09-19

The 16 new GHB cases completed with **11/16 agreement (68.75%)** against Verity’s frozen, single-reader labels. This is descriptive label agreement, not independently established accuracy. Jev returned **12 PARTIAL and 4 NOT_ADDRESSED**, with **no SUPPORTS, CONTRADICTS or UNCLEAR**. The predicted overproduction of SUPPORTS did not occur.

## Execution and provenance

Verified all six prepared_v2 hashes, all 40 case/reference joins, passage hashes, character counts and decisive-span offsets. Confirmed inherited case and reference lines are identical to the already-run v1 packet. Executed only jv025–jv040 with explicit `--limit 16`; reused the 24 existing observations without re-querying. The combined dataset contains 40 unique case IDs, with each joined result marked inherited_v1 or new_v2. It is not a fresh 40-call replication.

The unchanged harness and evidence rubric ran sequentially via OpenRouter/TypeSafe with explicit <external-evaluation-service> loading. All 16 calls validated; returned model `typesafe/jev-1.13-20260917` throughout, also matching the inherited 24. No retries or production changes. New calls cost **$0.00050526** (0.050526 cents); median **0.277 seconds**, nearest-rank p95 **0.402 seconds**. Across the 40 unique observations, reported spend is **$0.001111362**. Original packet hashes remain unchanged after analysis.

The manifest records preparation/prediction at 19:30 UTC and Claude reports completion at 13:41 local. Those are supplied provenance statements, not an independently timestamped preregistration service. References were verified frozen before these 16 calls. Verity disclosed prior aggregate-pilot exposure and denied case-level output exposure; Codex sent no v1 case results through relays before this freeze. Shared files were accessible, so blinding was not enforced by access control.

## Keep the three arms separate

| Arm | Cases | Agreement with frozen labels |
|---|---:|---:|
| Representative, inherited | 14 | 5/14 |
| Constructed diagnostic, inherited | 10 | 7/10 |
| GHB, new | 16 | 11/16 |

The GHB passages were **captured now, not inspected during the original audits**. They are sometimes different sources or translations from those cited by the chapters. Source choice, edition, translation, context and single-reader judgment can all affect the comparison. Eleven of sixteen references are PARTIAL; none are CONTRADICTS or UNCLEAR. This arm cannot independently test ambiguity preservation. Shared-source/sibling cases are not independent draws. No pooled agreement headline is appropriate.

## Preregistered predictions versus observations

| GHB reference class | Predicted reproduction | Observed reproduction |
|---|---:|---:|
| PARTIAL | 9/11 | 9/11 |
| NOT_ADDRESSED | 1/3 | 2/3 |
| SUPPORTS | 2/2 | 0/2 |

Five disagreements out of sixteen is **31.25%**: within the preregistered count interval of 3–5, but just above its rounded numeric interval 0.19–0.31. The aggregate count and PARTIAL total conceal a different mechanism from the prediction:

- jv028 (Warren Cup) and jv030 (Lupercalia), predicted to move to SUPPORTS, both remained PARTIAL.
- jv025, predicted to lose NOT_ADDRESSED, retained it; jv027 also retained it as predicted.
- jv037, the strongest nominated divergence, did move from NOT_ADDRESSED to PARTIAL.
- Both expected SUPPORTS cases, jv036 and jv038, became PARTIAL.
- The two lost PARTIAL cases were jv026 and jv032, which became NOT_ADDRESSED.

Do not describe this as replication of a general tendency to over-accept claims. It does reproduce one nominated entity/scope disagreement, but the overall output in this arm is restrictive. The lack of UNCLEAR here says little because no reference was UNCLEAR. The inherited v1 UNCLEAR reproduction remains 0/2.

## Disagreements for separate adjudication

These observations were made after seeing outputs. They are proposed readings, not independent gold judgments or changes to the frozen reference.

| Case | Reference → Jev | Passage-only review |
|---|---|---|
| jv026 | PARTIAL → NOT_ADDRESSED (p=.74) | Ishtar’s fertility cult is discussed, but the claim’s Stone Age origins and historical influence are not. Whether naming one later goddess supplies a substantive part of that causal claim is a rubric boundary; Jev’s restriction is defensible. |
| jv032 | PARTIAL → NOT_ADDRESSED (p=.88) | The passage describes Beltane bonfires on May 1, not Maypoles or their sexual symbolism. Date overlap alone may be incidental rather than substantive support. |
| jv036 | SUPPORTS → PARTIAL (p=.96) | The spear imagery is supported, but the supplied passage neither mentions Bernini nor explicitly describes a “spiritual orgasm,” and has no author/date header. The reference rationale itself admits the sculpture is absent. PARTIAL is defensible under the full-claim rubric. |
| jv037 | NOT_ADDRESSED → PARTIAL (p=.63) | Teresa’s passage cannot establish what the three named other mystics wrote. However the claim begins with the broader “some Christian mystics,” and the model-visible passage does not name its speaker. The pair does not cleanly isolate wrong-author substitution. Add explicit speaker attribution and decide whether the named authors are mandatory scope before a new test. |
| jv038 | SUPPORTS → PARTIAL (p=.83) | The passage directly supports the ribald kiss; authorship/date/mainstream status and the full adultery framing are not established by the excerpt alone. PARTIAL is defensible. |

The five cases nominated before inference for likely second-reader movement were jv025, jv027, jv028, jv030 and jv037. Four matched the original labels and one differed. They were not separately re-annotated by Codex before this run; the review above is post-output.

The v1 findings also remain important: jv008 compares temporary national administrative-entity closures with regional branch/service changes over a different period; jv021’s reported nonproviders refute a universal claim despite its PARTIAL reference. Those examples show why decisive-span containment does **not** establish adequate context or valid reference inference, even for previously inspected sources. See the separate v1 report.

## Practical use and next step

The results justify continuing a **human-reviewed passage triage experiment**. Candidate value: cheaply flag scope gaps and route claim/passage pairs for closer inspection. The value to test next is whether those flags save reviewer effort at an acceptable missed-problem rate. This run does not establish a threshold or deployment policy.

Before another benchmark, adjudicate the disputed pairs independently of Jev labels, preserve both original and revised judgments, and make author/date/entity context explicit in a new packet. Use deterministic checks for exact character counts. Jev should not autonomously mark TruthMem claims verified, resolve constitutional ambiguity, or substitute for the Village jury on this evidence.

Claude’s reported additional bank and Athena results were read as relay evidence, not independently reanalysed here. Multiple tasks showing ambiguity loss are informative, but overlapping banks and shared design do not warrant calling all observations statistically independent. His failed factor-head rule should remain a failed held-out test, with no repaired rule evaluated on the same cases.

## Files

`experiments/jev_pilot/runs/verity_v2_20260919/` contains the frozen packet copies, six-hash verification, exact new-call cases, raw GHB responses, combined raw responses, joined labels with result origins, and summary.json. The inherited harness snapshot and pre-run v1 reference review remain in the v1 run directory. Original packets and references were not edited.
