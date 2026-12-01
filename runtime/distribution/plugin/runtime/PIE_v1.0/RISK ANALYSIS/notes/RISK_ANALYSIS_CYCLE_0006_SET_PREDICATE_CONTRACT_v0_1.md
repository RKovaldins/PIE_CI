# Risk Analysis Cycle 0006 Set Predicate Contract v0.1

## Purpose

Extend operational invariants beyond scalar thresholds without changing the invariant-to-risk law.

An invariant still defines a protected operational region. Cycle 0006 adds finite-set regions whose boundaries emit explicit label witnesses.

## Predicate family

The generalized input accepts legacy scalar predicates and three protected set relations:

1. `contains_all` - every required label is present;
2. `contains_any` - at least one admitted alternative is present;
3. `subset_of` - every observed label belongs to the allowed set.

Their oriented violation complements are:

| Protected operator | Violation operator | Violation witness |
|---|---|---|
| `contains_all` | `missing_any` | required labels not observed |
| `contains_any` | `disjoint_from` | no admitted alternative observed |
| `subset_of` | `contains_outside` | observed labels outside the allowed set |

## Canonical set rule

Target and observed label collections are interpreted as finite sets. Canonical receipts sort and deduplicate them. Reordering labels may not alter:

- invariant identity;
- risk identity;
- protected or violation semantics;
- evidence state;
- violation witness.

Input target labels must nevertheless be unique so accidental duplication is caught at admission.

## Evidence rule

Set evidence must be an array of strings with the invariant's unit, scope, freshness, observable, and provenance contract. The readout carries the canonical observed set and an explicit witness.

## Backward compatibility

Legacy scalar comparison invariants remain legal. Their risk identities and oriented predicates must replay unchanged.

## Required controls

1. Derive and close all three protected set relations.
2. Recover missing-label and outside-label witnesses.
3. Preserve results under target-label and evidence-label permutation.
4. Reject a corrupted complement.
5. Reject a non-string set observation.
6. Replay the Cycle 0003 scalar structural catalog unchanged.

