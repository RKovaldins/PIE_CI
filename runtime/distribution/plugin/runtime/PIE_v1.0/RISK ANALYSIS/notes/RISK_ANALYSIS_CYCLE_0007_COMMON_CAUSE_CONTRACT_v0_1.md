# Risk Analysis Cycle 0007 Common-Cause Contract v0.1

## Purpose

Represent one upstream condition that branches into multiple risk, control, or observation routes without collapsing the descendant identities.

## Common-cause admission

A common-cause declaration requires:

1. one cause identity and activation rule;
2. at least two distinct descendant pressure routes;
3. recovery of every descendant risk from the admitted catalog;
4. any affected controls and evidence sources;
5. declared shared dependencies;
6. provenance and assumptions;
7. an explicit relative-completeness boundary.

## Factorization boundary

If one cause is an ancestor of risks \(r_i\) and \(r_j\), independent likelihood aggregation is withheld:

\[
c\rightarrow r_i,
\qquad
c\rightarrow r_j
\quad\Rightarrow\quad
\text{factorization requires a separate model}.
\]

Shared ancestry does not itself prove probabilistic dependence. It creates `independence_debt` and blocks default multiplication.

## Control boundary

Two controls sharing an admitted dependency cannot be represented as independent safeguards. Their individual identities remain, but their joint independence claim is rejected.

Cycle 0007 seats control dependency and co-failure structure. It does not yet estimate control effectiveness.

## Observation boundary

A common cause may disable or bias several admitted evidence sources. Surviving sources remain explicit; source count does not become confidence.

## Deletion law

Deleting the common-cause declaration removes its bundle and branching edges. It must not remove the pre-existing descendant risks, evidence, likelihood, or conflict receipts.

## Required controls

1. Seat one cause with at least two descendant risks.
2. Withhold joint factorization.
3. Detect shared-control non-independence.
4. Preserve an unaffected evidence source.
5. Delete the cause bundle without deleting descendant risks.
6. Preserve output under descendant-order permutation.
7. Reject an unknown descendant pressure.
8. Reject duplicate descendants used for artificial multiplicity.
9. Reject an independence claim contradicted by shared dependencies.

