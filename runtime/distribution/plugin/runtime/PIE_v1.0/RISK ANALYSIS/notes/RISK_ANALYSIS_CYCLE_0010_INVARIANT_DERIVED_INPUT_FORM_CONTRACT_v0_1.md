# Risk Analysis Cycle 0010 Invariant-Derived Input Form Contract v0.1

## Purpose

Convert every missing analysis seat into a comprehensible input obligation without inventing domain facts or writing a new questionnaire by hand for each domain.

## Governing projection

For an operational invariant:

\[
I=(S,P,H,C,O,A)
\]

where \(S\) is scope, \(P\) the protected predicate, \(H\) the time boundary, \(C\) the consequence, \(O\) the observation contract, and \(A\) the governing authority and provenance, derive:

\[
\operatorname{SeatReq}(I)
=
\{S^?,P^?,M^?,H^?,C^?,O^?,A^?\}.
\]

The question mark means the seat must be supplied, confirmed, or completed for the exact instance.

## Analysis-depth gates

1. `EXACT_RISK_DERIVATION` — exact domain, invariant, pressure, consequence, and authority.
2. `CURRENT_STATE_OBSERVATION` — observable, source, unit, scope, freshness, and provenance.
3. `LIKELIHOOD_CALIBRATION` — measure kind, conditioning, horizon, data, assumptions, and uncertainty.
4. `CONTROL_EFFECTIVENESS` — implementation, dependencies, availability, effectiveness measure, and evidence.
5. `CONSEQUENCE_AND_PRIORITY` — impact dimensions, scales, aggregation, and comparison authorization.
6. `DECISION_AUTHORIZATION` — risk appetite, acceptance rule, decision owner, escalation, and review.
7. `MONITORING_AND_UPDATE` — monitoring cadence, triggers, evidence expiry, change control, and reanalysis.

Later gates depend on earlier ones. A user may stop after exact risk derivation without pretending that likelihood or priority has been analyzed.

## Form laws

- Every invariant produces exactly one invariant card.
- Every pressure produces exactly one pressure card.
- Every declared domain input remains traceable into the form.
- Literal structure may prefill context, but it cannot seat authority, measurement, or acceptance.
- A seat marked `SEATED` requires a value, accountable authority, provenance, and effective date or version.
- Deleting an invariant removes its card and changes the form digest.
- Reordering declarations cannot change the canonical form.
- Deleting an essential generic rule rejects the form generator.

## Boundary

The generic form derives what must be answered. It does not answer those questions, certify the responder, choose the competent authority, or authorize operational action.

