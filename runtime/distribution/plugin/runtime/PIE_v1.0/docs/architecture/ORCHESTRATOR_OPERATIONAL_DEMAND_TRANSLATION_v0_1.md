# ORCHESTRATOR_OPERATIONAL_DEMAND_TRANSLATION_v0_1

\[
\text{ordinary language}
\to
\text{finite seat grammar}
\to
\text{Cycle 0010 input obligations}
\to
\rho_{\rm lang}
\to
\text{FailureReintegrate}
\]

## Purpose

Do **not** invent domain facts and do **not** pretend to understand free language completely.

Take a generic operational demand and project it into the already seated `RISK ANALYSIS` intake body:

\[
\text{operational demand}
\to
\text{typed invariants}
\to
\text{admitted pressures}
\to
\text{missing-seat obligations}
\]

This is a front-door adapter, not a new analysis engine.

## Governing reuse

The adapter inherits the `Cycle 0010` contract:

\[
I=(S,P,H,C,O,A)
\]

\[
\operatorname{SeatReq}(I)
=
\{S^?,P^?,M^?,H^?,C^?,O^?,A^?\}
\]

It also inherits the residue route:

\[
\rho_{\rm lang}
\to
\begin{cases}
\text{missing seat}\\
\text{missing separator}\\
\text{missing witness}
\end{cases}
\to
\text{FailureReintegrate}
\]

## What it emits

1. A `pie-risk-instance-input-form-v0.1` object with:
   - `domain_fields`
   - `declared_input_cards`
   - `invariant_cards`
   - `pressure_cards`
   - `control_cards`
   - `common_cause_cards`
   - `completion_summary`

2. A translation receipt describing:

\[
\text{language}
\to
\text{seat obligations}
\to
\text{residue carry if underseated}
\]

3. When needed, a `FailureReintegrate` receipt with the next lawful move.

## Boundary

The adapter may prefill context, but it cannot:

- certify truth,
- supply authority,
- invent provenance,
- seat missing measurements,
- erase ambiguity.

If the language does not close, the miss is carried as residue instead of being hidden.
