# On Common-Cause Ancestry and the Obstruction to Default Factorization v0.1

## Status

Cycle 0007 theorem candidate.

## Setup

Let \(c\) be an admitted upstream cause and let \(R(c)=\{r_1,\ldots,r_n\}\) be risks recovered through distinct descendant pressure routes, with \(n\geq2\).

Let \(K(c)\) be affected controls and \(E(c)\) affected evidence sources.

## Theorem - Common-Cause Ancestry Obstruction

If every descendant route and its ancestry are recoverable, then the common-cause projection may seat the bundle

\[
B_c=(c,R(c),K(c),E(c),\rho_c)
\]

while preserving every descendant risk as an individual object.

### Non-erasure

\[
\pi_R(B_c\oplus\mathcal R)=\mathcal R.
\]

Adding or deleting the bundle cannot create or erase the underlying risk catalog.

### Factorization obstruction

For distinct \(r_i,r_j\in R(c)\), the identity

\[
P(r_i\cap r_j)=P(r_i)P(r_j)
\]

is not authorized by the individual likelihood readouts. A separate joint model must establish the required conditional structure.

This is an authorization obstruction, not a proof that all shared-ancestor risks are statistically dependent.

### Shared-control obstruction

If controls \(k_i,k_j\) share dependency \(d\), then an independence claim for that pair contradicts the admitted dependency graph:

\[
d\rightarrow k_i,
\qquad
d\rightarrow k_j
\Rightarrow
\operatorname{Independent}(k_i,k_j)\text{ withheld}.
\]

### Observation-blindness conservation

Affected evidence sources are marked as jointly exposed. Unaffected sources remain visible as possible separators, but are not promoted to truth or confidence by source count.

### Multiplicity obstruction

Repeating one descendant pressure does not create a common-cause family. Descendant routes must be distinct.

### Representation invariance

Permuting cause descendants, controls, or affected sources does not change the canonical bundle or its ancestry.

## PIE inheritance

The common cause is a recoverable parent projected into a branching descendant field. PIE preserves the individual descendants, seats the shared ancestry, carries independence debt, and rejects false control separation.

## Nonclaims

This theorem does not establish:

- a universal joint probability model;
- statistical dependence from ancestry alone;
- control effectiveness;
- causal completeness;
- one best common-cause taxonomy.

