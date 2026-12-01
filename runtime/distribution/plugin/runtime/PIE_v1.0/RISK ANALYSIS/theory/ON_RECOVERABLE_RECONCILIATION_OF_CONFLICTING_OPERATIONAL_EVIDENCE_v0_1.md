# On Recoverable Reconciliation of Conflicting Operational Evidence v0.1

## Status

Cycle 0005 theorem candidate.

## Setup

For invariant \(I_i\), let \(E_i^+\) be fresh admitted records satisfying its protected predicate and \(E_i^-\) records satisfying the violation complement.

The raw evidence state conflicts when:

\[
E_i^+\neq\varnothing
\quad\land\quad
E_i^-\neq\varnothing.
\]

Let \(a\) be an independently sourced fresh record for the same invariant, and let \(\rho\) be a declared adjudication contract.

## Theorem - Recoverable Conflict Reconciliation

Suppose:

1. the raw conflict is preserved;
2. the named member set contains both orientations;
3. \(a\) is fresh, typed, and invariant-compatible;
4. the source of \(a\) is disjoint from member sources;
5. \(\rho\) fixes the decision rule, scope, provenance, and assumptions.

Then a scoped reconciled readout may be emitted:

\[
\operatorname{Resolve}_\rho(E_i^+,E_i^-,a)
\in
\{\text{SCOPED_RESOLVED_HOLD},\text{SCOPED_RESOLVED_BREACH}\}.
\]

### Raw-conflict conservation

The reconciliation is an added projection:

\[
(E_i^+,E_i^-)
\mapsto
(E_i^+,E_i^-,\operatorname{Resolve}_\rho).
\]

No conflicting record is erased or relabeled.

### Parent-layer conservation

Risk structure, evidence identity, and likelihood readouts remain unchanged under reconciliation.

### Default withholding

If no admitted route exists:

\[
\operatorname{Resolve}(E_i^+,E_i^-)=\text{UNRESOLVED_CONFLICT}.
\]

### Independence obstruction

If the adjudicator is a conflict member or shares a member source, independent adjudication is not established and the route is rejected.

### Disagreement witness requirement

A named member set containing only holds or only breaches does not recover the conflict it claims to resolve.

### Permutation invariance

Reordering the named conflict members does not alter the resolved readout or ancestry set.

## PIE inheritance

Cycle 0005 uses the Lane B evidence-circuit demand for separator pressure and independent observer replay. It also preserves PIE noncomparability: unresolved disagreement remains typed residue rather than being flattened into a preferred answer.

## Nonclaims

The theorem does not establish:

- that one adjudicator is universally authoritative;
- causal truth from agreement;
- probability or confidence from source count;
- universal sensor independence;
- one best evidence-fusion method.

