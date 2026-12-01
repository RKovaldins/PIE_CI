# On Evidence as a Non-Creative Risk Readout v0.1

## Status

Cycle 0003 theorem candidate.

## Setup

Let the structural risk catalog be

\[
\mathcal R_D=\operatorname{RiskGen}(\mathcal I_D,\mathcal P_D).
\]

Let an evidence record for invariant \(I_i\) be

\[
e=(i,o,v,u,t,s,\pi),
\]

where \(o\) is an admitted observable, \(v\) a typed value, \(u\) its unit, \(t\) its time, \(s\) its scope, and \(\pi\) recoverable provenance.

For assessment time \(\tau\), define the admission map

\[
A_\tau(e,I_i)\in
\{\text{hold},\text{breach},\text{stale},\text{conflict},\text{rejected}\}.
\]

The evidence readout is then an annotation:

\[
\operatorname{Read}_\tau:\mathcal R_D\times\mathcal E_D
\rightarrow
\mathcal R_D\times\mathcal S_E.
\]

## Theorem - Non-Creative Evidence Readout

If evidence admission preserves observable membership, value type, unit, scope, time orientation, freshness, and provenance, then:

### Identity conservation

\[
\pi_{\mathcal R}(\operatorname{Read}_\tau(\mathcal R_D,\mathcal E_D))
=\mathcal R_D.
\]

Evidence changes the epistemic state attached to a risk, not the risk's structural identity or ancestry.

### Current-breach soundness

`BREACH_OBSERVED` may be emitted only when at least one fresh admitted record satisfies the invariant's oriented violation predicate and no fresh admitted record contradicts it.

### Stale non-authority

If \(\tau-t\) exceeds the admitted freshness bound, the record cannot establish a current hold or current breach:

\[
\tau-t>\Delta_i
\Rightarrow
A_\tau(e,I_i)=\text{stale}.
\]

It remains historical evidence.

### Conflict conservation

If fresh admitted observations support both the protected predicate and its complement, the result is `CONFLICTING_CURRENT_EVIDENCE`. Selecting either side without a declared reconciliation rule is unlawful.

### Permutation invariance

For every permutation \(\sigma\) of the evidence records:

\[
\operatorname{Read}_\tau(\mathcal R_D,\mathcal E_D)
=
\operatorname{Read}_\tau(\mathcal R_D,\sigma\mathcal E_D).
\]

### Possibility-likelihood separation

Neither a hold nor a breach record supplies a probability measure. Likelihood remains unseated unless a separate calibration adapter closes.

## PIE inheritance

The evidence receipt is a recoverable projection of the observation record. Freshness, mismatch, conflict, and missing provenance are typed residue rather than erased failures. The Lane B evidence-circuit pattern is used here only as adjacent monitor machinery: typed proposals are tested before recovery language is admitted.

## Nonclaims

This theorem does not establish:

- universal sensor trust;
- universal freshness windows;
- causal attribution from correlation;
- probability from observation count;
- global pressure completeness;
- one best monitoring method.

