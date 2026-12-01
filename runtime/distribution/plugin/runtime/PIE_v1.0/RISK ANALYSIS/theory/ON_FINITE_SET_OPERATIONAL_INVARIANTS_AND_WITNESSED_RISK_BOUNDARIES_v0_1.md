# On Finite-Set Operational Invariants and Witnessed Risk Boundaries v0.1

## Status

Cycle 0006 theorem candidate.

## Setup

Let \(X\) be a finite observed label set and \(T\) a finite target set declared by an operational invariant.

Define three protected regions:

\[
A_{\forall}(T)=\{X:T\subseteq X\},
\]

\[
A_{\exists}(T)=\{X:X\cap T\neq\varnothing\},
\]

\[
A_{\subseteq}(T)=\{X:X\subseteq T\}.
\]

Their violation regions are:

\[
V_{\forall}(T)=\{X:T\setminus X\neq\varnothing\},
\]

\[
V_{\exists}(T)=\{X:X\cap T=\varnothing\},
\]

\[
V_{\subseteq}(T)=\{X:X\setminus T\neq\varnothing\}.
\]

## Theorem - Finite-Set Boundary Closure

For every finite \(X,T\), each protected predicate above has an exact oriented complement:

\[
X\in A_k(T)\iff X\notin V_k(T),
\qquad
X\in V_k(T)\iff X\notin A_k(T).
\]

Furthermore, every violation has a finite recoverable witness:

- \(T\setminus X\) for `missing_any`;
- the empty intersection \(X\cap T=\varnothing\) for `disjoint_from`;
- \(X\setminus T\) for `contains_outside`.

### Representation invariance

For permutations \(\sigma,\pi\):

\[
P(\sigma X,\pi T)=P(X,T).
\]

Risk identity and evidence readout therefore depend on set content, not list order.

### Recoverability

Every emitted set-valued risk preserves the canonical parent predicate, its exact complement, pressure ancestry, consequence, and evidence witness contract.

### Scalar conservation

The set extension is additive. Existing scalar comparisons retain their previous risk identities and complement orientation.

### Type obstruction

A non-string member cannot enter a `set[string]` observation. It is rejected rather than coerced into a label.

## PIE inheritance

The theorem extends the Cycle 0001 protected-region interpretation and Cycle 0003 evidence readout. Canonical set projection removes representational order while preserving real label separators and typed residue.

## Nonclaims

This theorem does not establish:

- semantic equivalence between differently named labels;
- fuzzy membership;
- weighted labels;
- infinite-set computability;
- one universal ontology.

