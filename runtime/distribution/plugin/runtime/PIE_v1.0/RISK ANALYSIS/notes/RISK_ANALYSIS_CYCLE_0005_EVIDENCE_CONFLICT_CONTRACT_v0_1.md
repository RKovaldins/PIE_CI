# Risk Analysis Cycle 0005 Evidence Conflict Contract v0.1

## Purpose

Make current evidence conflict explicit and permit a scoped resolution only through a declared, recoverable route.

Conflict is not evidence failure. It is a real state:

\[
\text{fresh admitted hold evidence}
\land
\text{fresh admitted breach evidence}.
\]

## Default rule

Without a valid reconciliation route, the result is `UNRESOLVED_CONFLICT`. The system may not select the newest, strongest-looking, or most convenient record by implication.

## Cycle 0005 route

The first allowed route is `independent_adjudication`.

It requires:

1. a parent invariant whose raw state is `CONFLICTING_CURRENT_EVIDENCE`;
2. named conflict members containing at least one admitted hold and one admitted breach;
3. a fresh admitted adjudicator record for the same invariant;
4. an adjudicator source independent of every named conflict-member source;
5. a declared `adjudicator_predicate_read` decision rule;
6. scope, method, sources, and assumptions;
7. preserved raw evidence and ancestry.

The result is scoped resolution, not deletion of disagreement and not universal truth.

## Preservation boundary

Reconciliation may not alter:

- risk identity or ancestry;
- raw evidence records or digests;
- the raw `CONFLICTING_CURRENT_EVIDENCE` state;
- likelihood readouts;
- consequence identity.

It adds a separate reconciled readout.

## Required controls

1. Carry conflict explicitly when no route is supplied.
2. Resolve one conflict through an independent adjudicator.
3. Preserve all raw evidence and parent layers.
4. Preserve output under conflict-member permutation.
5. Reject a member reused as adjudicator.
6. Reject a member set that does not demonstrate disagreement.
7. Reject an unknown resolution kind.

