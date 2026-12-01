# On Likelihood as a Typed Non-Erasing Calibration Family v0.1

## Status

Cycle 0004 theorem candidate.

## Setup

Let \(\mathcal R_D\) be a closed structural risk catalog and \(\mathcal E_D\) its admitted evidence readout. Let

\[
\Lambda_D=\{\lambda_j\}
\]

be a family of declared likelihood adapters. Each adapter carries a type

\[
\tau_j\in\{\text{rate},\text{probability},\text{scenario weight},\text{ordinal}\},
\]

plus target, scope, horizon, route parameters, and provenance.

The likelihood operation is

\[
\operatorname{LikelihoodRead}(\mathcal R_D,\mathcal E_D,\Lambda_D)
=
(\mathcal R_D,\mathcal E_D,\mathcal L_D).
\]

## Theorem - Typed Non-Erasing Calibration

If every adapter has recoverable target ancestry, an allowed route type, complete route parameters, explicit scope and horizon, and recoverable provenance, then:

### Structural and evidential conservation

\[
\pi_{\mathcal R,\mathcal E}
\operatorname{LikelihoodRead}(\mathcal R_D,\mathcal E_D,\Lambda_D)
=
(\mathcal R_D,\mathcal E_D).
\]

Likelihood annotation cannot create, erase, or rename risks or evidence.

### Measure fidelity

Each output retains its measure class. No lawful projection silently converts rate, probability, scenario weight, or ordinal class into another.

### Scoped comparability

For readouts \(l_a,l_b\), direct comparison is admitted only if:

\[
\tau_a=\tau_b,
\quad
S_a=S_b,
\quad
H_a=H_b,
\quad
U_a=U_b
\]

where \(U\) is required only for unit-bearing classes. Otherwise comparison is typed as withheld.

### No-free-calibration

An evidence multiset does not itself determine a likelihood:

\[
\mathcal E_D\not\Rightarrow\mathcal L_D
\]

without an admitted adapter specifying exposure, conditioning, scenario semantics, or ordinal scale.

### Route rejection

Unknown adapter kinds and malformed route parameters cannot be optimized or guessed into validity. They are rejected while the parent risk and evidence catalog remains seated.

### Permutation invariance

Reordering independent adapter declarations does not change the recovered likelihood readouts or their comparison boundaries.

## PIE inheritance

Cycle 0004 uses the PIE runtime closure and the adjacent constants-monitor rule:

\[
\text{declared route}
\rightarrow
\text{typed readout}
\rightarrow
\text{comparison or residue}.
\]

Known routes are monitored rather than optimized; unknown routes are rejected. Provenance and normalization orientation remain visible.

## Nonclaims

This theorem does not establish:

- one best likelihood method;
- model validity outside its declared scope;
- causal identification;
- calibrated probability from an ordinal label;
- probability from a scenario weight;
- a universal cross-domain risk ranking.

