# Jev on Verity’s frozen passage-support packet — 2026-09-19

All 24 requests completed as VALID_SHADOW with TypeSafe, returned model `typesafe/jev-1.13-20260917`. Total reported cost **$0.000606102** (0.0606 US cents); median request latency **0.225 seconds**, nearest-rank p95 **0.329 seconds**. <external-evaluation-service> was loaded explicitly from Village `.env`; no credential is stored in results. No retries, duplicate run, reference edits, or production integration.

## Agreement, not accuracy

| Arm | Frozen-label agreement | Per reference class: matches / cases |
|---|---:|---|
| Representative | 5/14 (35.7%) | SUPPORTS 1/2; PARTIAL 1/3; CONTRADICTS 2/6; NOT_ADDRESSED 1/2; UNCLEAR 0/1 |
| Constructed diagnostic | 7/10 (70%) | SUPPORTS 3/3; PARTIAL 2/3; CONTRADICTS 1/1; NOT_ADDRESSED 1/2; UNCLEAR 0/1 |
| GHB extension | Not run | Verity is preparing this separately |

Excluding the scanline instrument-output case jv014 leaves representative agreement 5/13. Representative prevalence is error-hunting prevalence; nine cases come from one audit. These are small, dependent samples. There is no validated accuracy estimate here.

The frozen preregistration expected UNCLEAR reproduction 0/2 and PARTIAL 4/6: actuals are **0/2 and 3/6**. Its proposed 20–35% pooled mismatch interval missed the observed 50%; that pooled number is recorded only to score the preregistration, not as a combined performance headline. Its label-based “misclassification” language is too strong where references are contestable. jv001 reproduced PARTIAL despite the prediction; jv018 moved to CONTRADICTS rather than the predicted PARTIAL/SUPPORTS. Verity disclosed aggregate-pilot exposure before preregistration.

## Review findings

The following are Codex’s passage-only interpretations, not revised gold labels. The original references remain frozen. Four nominated contested cases were reviewed before seeing Jev output; that review is saved separately, and was blind to Jev but not to Verity’s labels. All observations below beyond that review are post-output inspection and need independent adjudication.

| Case | Frozen → Jev | Assessment |
|---|---|---|
| jv002 | CONTRADICTS → NOT_ADDRESSED | Passage supplies rural distance categories, but does not itself establish their relationship to metropolitan statistical boundaries. The reference imports a definitional inference that merits review. |
| jv005 | NOT_ADDRESSED → CONTRADICTS | Jev appears to conflate national rural prevalence with an isolated-rural subgroup. National 22.3% does not refute subgroup 40–50%. The claim also has an unresolved “that number” referent. |
| jv006 | PARTIAL → NOT_ADDRESSED | The supplied excerpt is only a branch name, address and hours. The reference’s FEMA/disaster context is absent. Jev’s answer is defensible on the supplied text. |
| jv008 | CONTRADICTS → NOT_ADDRESSED | Six temporarily closed administrative entities in FY2023 cannot refute regional branch reductions or service contractions over 2020–2023. Unit, period and outcome differ. Jev’s answer is defensible. |
| jv009 | SUPPORTS → PARTIAL | Passage is rural/city revenue per capita; claim describes library costs in a range. Jev’s restriction is defensible. |
| jv010 | CONTRADICTS → SUPPORTS | The intended author/story is absent from the supplied claim and passage. Neither categorical contradiction nor full support is warranted without that referent. UNCLEAR is a plausible passage-only label. |
| jv012 | CONTRADICTS → SUPPORTS | Exact quoted string is 36 characters including spaces, verified with Python `len`, rather than 26. Jev appears to accept the quoted description instead of checking the string. Deterministic counting belongs outside a classifier. |
| jv013 | PARTIAL → CONTRADICTS | Earlier-round intended author/work is absent; neither reference nor Jev is securely supported by this pair alone. Flagged before execution. |
| jv014 | UNCLEAR → NOT_ADDRESSED | Numeric glyph bounds and a fragment of glyph zero do not resolve the last numeral. Keep this instrument-output case separate. |
| jv015 | NOT_ADDRESSED → PARTIAL | Jev gives partial support to an event from an uncorroborated allegation. This fails the frozen allegation/event boundary. |
| jv018 | UNCLEAR → CONTRADICTS | Contingent commencement does not establish that the condition remains unmet. Jev again selects a definite relation on inadequate context. |
| jv021 | PARTIAL → CONTRADICTS | Only 61% of responding clinics report telehealth. Assuming the survey reports accurately, observed nonproviders refute “all,” even with nonresponse. Jev’s contradiction is defensible; reference PARTIAL overlooks the universal quantifier. |

Selected-label probabilities are recorded, not calibrated. In particular jv012 selects SUPPORTS at 0.84 despite the directly checkable count. No probability gate was applied to this evidence run.

**Span containment is necessary but insufficient.** It proves a nominated substring was supplied, not that the pair includes the required context or that the reference inference is valid. The relay’s stronger claim that containment rules out retrieval/context problems is not justified. The frozen READY prose also has a count typo: actual non-null decisive spans are 18, null spans 6.

## Implications and handoff

Jev remains worth exploring as an inexpensive review aid, but this packet does not establish reliable autonomous verification. It exposes model errors and reference/context defects together. Fix explicit entity/referent context in a separately versioned packet, use deterministic tools for exact counts, and have another reader adjudicate the disputed relationships before interpreting accuracy. Do not silently relabel toward Jev.

The GHB follow-up must remain a distinct arm: passages captured now, not references inspected during the original audit. Case-level v1 results have not been sent to Verity or Claude while she prepares its references. This avoids actively feeding the results into preparation; shared files are accessible, so it is not an access-controlled blind. Ask for a freeze timestamp and exposure disclosure with the follow-up packet, then release the detailed adjudication queue.

## Audit trail

`experiments/jev_pilot/runs/verity_v1_20260919/` contains copied frozen cases/reference/manifest, verification hashes, a harness snapshot, pre-run reference review, raw responses, joined labels, and machine-readable summary. All five source hashes were verified before execution and after analysis. Model requests contain only the original allowlisted claim/passage state and unchanged evidence rubric; source/reference metadata were not sent.
