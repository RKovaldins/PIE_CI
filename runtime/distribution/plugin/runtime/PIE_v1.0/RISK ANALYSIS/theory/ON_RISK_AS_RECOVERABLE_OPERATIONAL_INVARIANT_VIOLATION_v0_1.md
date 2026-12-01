# On Risk as Recoverable Operational-Invariant Violation v0.1

## Status

Cycle 0001 theorem candidate with executable PIE validation.

## Definitions

Let \(\Omega\) be a typed trajectory space. An operational invariant is a predicate

\[
I_i:\Omega\rightarrow\{0,1\}
\]

whose true region is required for continued operation:

\[
A_i=\{\omega\in\Omega:I_i(\omega)=1\}.
\]

It is not required to be an absolute truth. It is a declared viability demand.

Let \(\mathcal P\) be the admitted pressure/dynamics family. A pressure \(p\in\mathcal P\) induces a typed set of reachable trajectories \(\operatorname{Reach}(p)\).

The possible-risk set for invariant \(I_i\) under pressure \(p\) is

\[
R_{i,p}=\{\omega\in\operatorname{Reach}(p):I_i(\omega)=0\}.
\]

A risk witness is a receipted object

\[
r=(i,p,\omega,\tau,c,w,\rho)
\]

carrying parent invariant \(i\), pressure \(p\), violating trajectory or boundary \(\omega\), horizon \(\tau\), consequence \(c\), evidence \(w\), and unresolved residue \(\rho\).

## Theorem — Recoverable Operational Risk Generation

Given:

1. a finite typed invariant family \(\mathcal I\);
2. an admitted pressure family \(\mathcal P\) or explicitly seeded risk family;
3. structured invariant predicates whose complements are computable;
4. preserved ancestry and provenance;

the invariant-to-risk projection has the following properties.

### 1. Soundness

Every emitted risk witnesses violation of a declared operational invariant:

\[
r\in\operatorname{RiskGen}(\mathcal I,\mathcal P)
\Rightarrow
\exists I_i\in\mathcal I:\ I_i(r)=0.
\]

### 2. Relative completeness

If \(\mathcal P\) covers all admitted reachable violation routes and the generator enumerates all compatible invariant-pressure pairs, then the emitted catalog is complete relative to \((\mathcal I,\mathcal P)\):

\[
\forall \omega\in\operatorname{Reach}(\mathcal P),
\quad
\bigl(\exists i:I_i(\omega)=0\bigr)
\Rightarrow
\exists r\in\mathcal R:\ r\text{ witnesses that violation}.
\]

This is not absolute completeness. Unknown pressures remain typed absence.

### 3. Recoverability

If each risk preserves its parent invariant identifier, canonical digest, accepted side, and violation boundary, then the parent invariant is recoverable from its descendant receipt:

\[
\operatorname{RecoverInvariant}(r)=I_i.
\]

Equivalently, for Boolean invariant predicates:

\[
I_i=1-\mathbf 1_{R_i}
\]

on the admitted trajectory domain, with boundary orientation supplied by the preserved comparator.

### 4. Category non-erasure

Let \(q:\mathcal R\rightarrow\mathcal C\) classify risks. Categories may form a partition, cover, hierarchy, or multi-label quotient, but lawful classification preserves risk ancestry:

\[
q(r_1)=q(r_2)
\not\Rightarrow
r_1=r_2.
\]

Therefore reclassification cannot remove a risk or merge distinct parent invariants without explicit residue.

### 5. Domain-label invariance

For any relabeling \(\phi\) that preserves predicates, pressures, consequences, horizons, and ancestry:

\[
\operatorname{RiskGen}(\phi(\mathcal I),\phi(\mathcal P))
=
\phi\bigl(\operatorname{RiskGen}(\mathcal I,\mathcal P)\bigr).
\]

Thus the construction is domain neutral. The domain enters through the input invariants, pressures, observables, consequences, and optional category vocabulary.

### 6. Possibility–likelihood separation

Risk existence does not imply calibrated probability:

\[
R_{i,p}\neq\varnothing
\not\Rightarrow
\Pr(R_{i,p})\text{ is known}.
\]

Likelihood requires an admitted measure, model, or empirical calibration surface. Without one, `likelihood_unseated` must be carried.

## Proof

Soundness follows by construction because the generator emits only the complement predicate of a typed parent invariant under an admitted pressure or explicit seed.

Relative completeness follows from exhaustive enumeration over the declared invariant-pressure compatibility relation, provided the declared pressure family covers the admitted reachable space. Any uncovered real-world pressure is outside the theorem's claimed domain and remains pressure-coverage residue.

Recoverability follows because each descendant preserves the canonical parent digest and the oriented predicate boundary. Removing parent identity or changing the boundary destroys recovery and must fail closure.

Category non-erasure follows because classification is applied after risk generation and stores membership without replacing risk identity.

Domain-label invariance follows because generation depends on typed structure rather than the human-readable domain name.

Possibility–likelihood separation follows because nonempty reachability establishes existence, whereas probability additionally requires a measure over trajectories.

## PIE derivation

This theorem is a direct specialization of PIE's rule that higher structure is lawful only when it recovers lower structure:

\[
B=\Pi(A),\qquad R(B,\rho_{A/B})=A.
\]

Here:

- \(A\) is the operational-invariant family;
- \(B\) is the projected risk catalog;
- \(\rho_{A/B}\) is unmodeled pressure, uncalibrated likelihood, taxonomy debt, and observation debt;
- \(R\) is parent-invariant recovery from every risk receipt.

The theorem therefore treats failure as typed descendant structure, not discarded error.

## Falsification conditions

Reject or restrict the theorem instance if:

- a risk lacks a declared parent invariant;
- the violation predicate is not the parent's lawful complement;
- a category erases distinct ancestry;
- a likelihood is asserted without an admitted measure or calibration receipt;
- completeness is claimed beyond the admitted pressure family;
- domain relabeling changes the structural output.

## Compression

\[
\boxed{
\text{operational invariants define what must hold;}
\quad
\text{admitted pressures derive how it may fail.}
}
\]

