# Generic Risk Instance Input Form v0.1

## Choose the analysis depth

Stop honestly at the depth you can support:

1. exact risk derivation;
2. current-state observation;
3. likelihood calibration;
4. control effectiveness;
5. consequence and priority comparison;
6. decision authorization;
7. monitoring and update.

## Domain card

- Exact operation or mission:
- Assets, people, processes, locations, and phases included:
- Explicit exclusions:
- Governing organization and competent authorities:
- Applicable legal, contractual, technical, and medical sources:
- Version/effective date:

## Repeat for every operational invariant

- What exact scope must remain protected?
- What exact value, threshold, state, set, or deadline must hold?
- What measurement semantics, units, and type determine hold versus breach?
- Over what interval, averaging time, mission phase, or deadline?
- What exact operational end state occurs on breach?
- What observations can establish hold or breach, with what source and freshness?
- Who owns and approves this invariant, and from which provenance?

## Repeat for every pressure route

- What activates the pressure?
- Through what physical, causal, financial, organizational, or informational path does it travel?
- Why can it cross each named invariant boundary?
- What observation detects its activation or progression?

## Repeat for every control

- Is the control actually implemented and available in the relevant state?
- What dependencies or common causes can disable it?
- What evidence measures effectiveness against each target pressure?

## Evidence and likelihood

- Which evidence records are admitted?
- What are their source, method, unit, scope, timestamp, freshness, and transformation chain?
- Which likelihood kind is available: empirical rate, declared probability, scenario weight, ordinal class, or another explicit measure?
- What are its conditioning, horizon, data, assumptions, uncertainty, and validity domain?

## Consequence, priority, and decision

- Which impact dimensions are measured?
- Which comparisons or aggregation rules are authorized?
- What acceptance, escalation, and risk-appetite rules apply?
- Who may make and review the decision?

## Completion rule

A field is `SEATED` only when it has a value, accountable authority, provenance, and effective date or version. Otherwise it remains `REQUIRED_UNSEATED` or `PARTIAL_REQUIRES_CONFIRMATION`.

