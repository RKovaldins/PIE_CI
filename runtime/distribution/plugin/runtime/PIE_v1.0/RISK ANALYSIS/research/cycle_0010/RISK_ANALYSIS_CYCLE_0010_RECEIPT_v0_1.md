# Risk Analysis Cycle 0010 Receipt v0.1

## Verdict

`RISK_ANALYSIS_CYCLE_0010_INVARIANT_DERIVED_INPUT_FORMS_ACCEPTED_WITH_RESIDUE`

Cycle 0010 seats a generic rule pack that derives missing input obligations from typed invariants, pressures, controls, and common causes.

## Generic projection

Each invariant produces one card containing:

- exact scope;
- predicate target;
- measurement semantics;
- temporal boundary;
- consequence definition;
- observation contract;
- governing authority and provenance.

Each pressure produces activation, route, target-compatibility, and detection obligations. Controls and common causes add implementation, dependency, effectiveness, shared-exposure, and joint-model obligations.

## Analysis-depth separation

The forms preserve seven gates:

1. exact risk derivation;
2. current-state observation;
3. likelihood calibration;
4. control effectiveness;
5. consequence and priority;
6. decision authorization;
7. monitoring and update.

Every generated form currently stops honestly at `EXACT_RISK_DERIVATION`.

## Generated forms

| Domain | Compressed input packages | Detailed seats | Invariant cards | Pressure cards |
|---|---:|---:|---:|---:|
| CBRN / HazMat mission | 9 | 145 | 8 | 13 |
| EIB university campus | 10 | 149 | 9 | 12 |
| Small-satellite mission | 11 | 156 | 9 | 12 |

The detailed seat count includes every later observation, likelihood, control, priority, decision, and monitoring obligation. The quick-start forms compress the first interaction into 9-11 coherent domain input packages while retaining traceability to the detailed cards.

## Controls

- all three domain forms generated: `PASS`
- invariant and pressure card coverage: `PASS`
- declared input traceability: `PASS`
- declaration-order permutation invariance: `PASS`
- essential generic rule deletion rejected: `PASS`
- invariant deletion changes the form visibly: `PASS`
- field falsely marked seated rejected: `PASS`
- answer without authority/provenance/version rejected: `PASS`

Deleting the generic `observation_contract` rule rejects the form generator with `generic_form_required_rule_missing`.

Deleting the radiological-monitoring invariant from the CBRN pack removes exactly one invariant card and changes the form signature. The deletion cannot disappear inside the questionnaire.

## Completion law

A seat is `SEATED` only if all four exist:

1. response;
2. accountable authority;
3. provenance;
4. effective date or version.

Structural prefill is context, not an answer.

## Promotion read

The missing seats are now executable input obligations rather than prose residue. The next lawful move is to choose a domain and requested analysis depth, complete its quick-start exact-instance form, validate its authority and provenance, and compile the answers into an exact domain instance.

