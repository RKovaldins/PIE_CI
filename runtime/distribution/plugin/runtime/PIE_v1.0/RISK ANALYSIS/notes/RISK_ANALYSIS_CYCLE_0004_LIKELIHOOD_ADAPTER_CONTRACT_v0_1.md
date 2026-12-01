# Risk Analysis Cycle 0004 Likelihood Adapter Contract v0.1

## Purpose

Seat likelihood as an optional typed projection over an existing structural risk and evidence catalog.

The universal layer does not choose a probability theory or scoring ideology. It admits declared routes and preserves what each route actually means.

## Allowed route classes

Cycle 0004 admits four route classes:

1. `empirical_rate` - observed events divided by declared exposure;
2. `declared_probability_model` - a probability emitted by an identified model under stated conditioning and horizon;
3. `scenario_weight` - a planning weight inside an identified scenario set;
4. `ordinal_class` - a label on an explicitly ordered domain scale.

An adapter outside this registry is rejected. The runner does not infer a route from its fields.

## Required adapter ancestry

Every adapter must preserve:

- adapter identity;
- target pressure and resulting risk identities;
- measure class;
- scope and horizon;
- source identifiers;
- method identity;
- assumptions;
- route-specific parameters.

## Comparison boundary

Two readouts are directly comparable only when their measure class, scope, horizon, and required units agree. Cross-class comparison is withheld by default.

In particular:

- an empirical rate is not automatically a horizon probability;
- a declared probability is not automatically empirically calibrated;
- a scenario weight is not automatically a real-world frequency;
- an ordinal label is not a number.

## No-free-calibration rule

Observation count alone does not create likelihood. A sampling design, exposure denominator, model, scenario contract, or elicitation scale must be admitted through an allowed route.

## Required controls

1. Preserve structural risk and evidence identity.
2. Execute all four allowed route classes.
3. Compute the empirical rate only from positive exposure.
4. Prevent ordinal-to-numeric conversion.
5. Withhold cross-measure ranking.
6. Preserve output under adapter permutation.
7. Reject zero exposure.
8. Reject an undeclared route kind.

