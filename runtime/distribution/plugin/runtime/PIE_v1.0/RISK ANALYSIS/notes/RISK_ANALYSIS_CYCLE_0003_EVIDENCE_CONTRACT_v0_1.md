# Risk Analysis Cycle 0003 Evidence Contract v0.1

## Purpose

Seat observation and evidence as a first-class risk-analysis surface without allowing evidence to rewrite structural risk identity or manufacture likelihood.

Cycle 0003 answers a narrower question than probability:

> What may the system lawfully say about the present evidential state of an already-derived risk?

## Required evidence record

Every observation must declare:

1. the invariant it bears on;
2. an observable admitted by that invariant;
3. the observed value and unit;
4. the observation time and assessment time;
5. the operational scope;
6. a recoverable source record and transformation chain.

The runner computes a canonical receipt digest after admission. A digest proves record identity and ancestry, not truth.

## Evidence states

- `ADMITTED_HOLD` - a fresh, typed observation satisfies the protected predicate;
- `ADMITTED_BREACH` - a fresh, typed observation satisfies its violation complement;
- `WITHHELD_STALE` - the observation is typed but too old for a current-state claim;
- `REJECTED_*` - scope, unit, observable, time, type, or provenance does not close;
- `CONFLICTING_CURRENT_EVIDENCE` - admitted fresh observations disagree.

Stale, rejected, and conflicting evidence remain visible. None is silently converted into a current breach or hold.

## Structural boundary

Evidence annotates risk receipts. It may not alter:

- `risk_id`;
- invariant ancestry;
- pressure ancestry;
- protected or violation predicates;
- consequence identity.

An observation that suggests an unmodeled route becomes pressure-discovery residue for a later cycle. It does not silently mutate the current catalog.

## Likelihood boundary

An observed breach is not a probability estimate. Repeated records are not frequencies unless a sampling design, exposure denominator, and calibration rule are separately admitted.

## Required controls

1. Preserve the Cycle 0002 structural catalog under evidence annotation.
2. Admit fresh Boolean and categorical observations.
3. Withhold a stale breach from current-state authority.
4. Preserve the result under evidence-record permutation.
5. Reject a provenance-corrupted evidence route.
6. Keep likelihood unseated.

