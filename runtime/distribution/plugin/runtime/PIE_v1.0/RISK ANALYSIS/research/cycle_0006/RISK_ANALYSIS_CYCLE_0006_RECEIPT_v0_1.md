# Risk Analysis Cycle 0006 Receipt v0.1

## Verdict

`RISK_ANALYSIS_CYCLE_0006_FINITE_SET_PREDICATE_FAMILY_ACCEPTED_WITH_RESIDUE`

Cycle 0006 extends operational invariants from scalar comparisons to finite-set and multi-label boundaries while preserving the original scalar generator.

## Executed predicates

- `contains_all` -> violation `missing_any`
- `contains_any` -> violation `disjoint_from`
- `subset_of` -> violation `contains_outside`

Three structural risks close under the same invariant-to-risk route.

## Evidence readouts

- required channels -> `ADMITTED_BREACH`; witness `missing_labels: [text]`
- recovery alternatives -> `ADMITTED_HOLD`; witness `matching_labels: [backup]`
- allowed regions -> `ADMITTED_BREACH`; witness `outside_labels: [external]`

## Controls

- all three set relations seated: `PASS`
- explicit witness recovery: `PASS`
- target-label permutation invariance: `PASS`
- evidence-label permutation invariance: `PASS`
- corrupted complement rejection: `PASS`
- non-string observation rejection: `PASS`
- scalar structural backward compatibility: `PASS`

Reordering both declared and observed labels produces the same risk and evidence signatures.

## Negative controls

Replacing a violation operator with the wrong complement rejects closure with `predicate_complement_failure`.

Adding a numeric member to `set[string]` evidence rejects closure with `evidence_value_or_time_invalid` rather than coercing the member into a label.

## PIE inheritance

The runner uses `PIEMainOperatorV18.runtime_closure_cycle`. Canonical set projection removes list-order representation while retaining real label separators, parent digests, pressure ancestry, and typed witnesses.

## Scalar conservation

The Cycle 0003 controlled-access scalar pack was regenerated through the generalized engine. Risk identifiers, parent digests, pressure ancestry, protected predicates, violation predicates, and consequences match the prior structural catalog.

## Carried residue

- likelihood is unseated for the new replay domain;
- categories remain provisional;
- pressure coverage remains relative to admitted routes;
- fuzzy, weighted, cardinality, and infinite-set predicates remain open;
- likelihood and conflict adapters have not yet been replayed over set-valued evidence.

## Promotion read

Finite-set invariant support is seated without breaking the scalar core. The next emitted route is common-cause, feedback, and control structure.

