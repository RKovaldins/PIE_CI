# On the Minimum Bedrock for Universal Operational Risk v0.1

## Status

Cycle 0002 refinement theorem candidate.

## Governing claim

A risk-analysis method is universally instantiable when its governing transformation depends only on typed operational structure and commutes with lawful domain binding.

It need not impose one universal taxonomy, score, probability model, or optimization objective.

## Five-surface factorization

For an operational domain \(D\), define:

\[
\mathcal B_D=(\mathcal I_D,\mathcal P_D,\mathcal C_D,\mathcal L_D,\mathcal E_D)
\]

where:

- \(\mathcal I_D\) is the invariant family;
- \(\mathcal P_D\) is the direct, dependency, compound, and seeded pressure family;
- \(\mathcal C_D\) is the category quotient;
- \(\mathcal L_D\) is the likelihood/calibration layer;
- \(\mathcal E_D\) is the evidence and provenance layer.

The universal generator acts first on invariants and failure routes:

\[
\mathcal R_D=\operatorname{RiskGen}(\mathcal I_D,\mathcal P_D).
\]

Categories and likelihoods are later typed projections:

\[
q_D:\mathcal R_D\rightarrow\mathcal C_D,
\qquad
\ell_D:\mathcal R_D\rightarrow\mathcal L_D.
\]

## Theorem — Minimum-Bedrock Portability

Suppose each domain binding preserves:

1. structured invariant predicates;
2. oriented violation complements;
3. declared failure-route compatibility;
4. parent ancestry and canonical provenance;
5. consequence identities;
6. the distinction between possibility and likelihood.

Then the same risk generator is portable across domains in the following precise sense.

### Structural soundness

Every emitted direct, dependency, compound, or seeded risk has at least one target invariant and a lawful violation boundary.

### Multi-parent recoverability

Dependency and compound risks preserve every parent needed to reconstruct why the target invariant is threatened. Removing a required parent makes the risk nonrecoverable and forces rejection.

### Taxonomy independence

Replacing or refining \(q_D\) cannot change the identity or ancestry of \(\mathcal R_D\):

\[
\operatorname{Id}(\mathcal R_D)
=
\operatorname{Id}(q'_D(\mathcal R_D)).
\]

### Pressure-expansion monotonicity

If an admitted pressure family is expanded without changing prior inputs,

\[
\mathcal P_D\subseteq\mathcal P'_D,
\]

then prior derived risk identities remain present:

\[
\operatorname{RiskGen}(\mathcal I_D,\mathcal P_D)
\subseteq
\operatorname{RiskGen}(\mathcal I_D,\mathcal P'_D).
\]

This does not say severity or ranking remains unchanged.

### Domain-binding commutation

For a structure-preserving domain binding \(\phi_D\):

\[
\operatorname{RiskGen}(\phi_D(\mathcal I),\phi_D(\mathcal P))
=
\phi_D(\operatorname{RiskGen}(\mathcal I,\mathcal P)).
\]

The generator is therefore general while every factual risk remains domain-bound.

## Why this is bedrock rather than a best-method claim

The theorem does not choose:

- expected loss versus tail loss;
- qualitative versus quantitative likelihood;
- one consequence currency;
- one category hierarchy;
- one decision utility;
- one acceptable risk threshold.

Those choices belong to explicit domain modules. The bedrock only prevents them from erasing operational demands, causal routes, evidence debt, or failed recovery.

## PIE inheritance

Cycle 0002 inherits the Cycle 0001 theorem and PIE's recoverability law:

\[
B=\Pi(A),\qquad R(B,\rho_{A/B})=A.
\]

The risk catalog is lawful only while its operational invariant ancestry remains recoverable. Cross-domain replay validates portability locally; global promotion remains open.

