# Domain-Neutral Risk Analysis

This is a single-lane PIE instantiation that derives possible risks from typed operational invariants and an admitted pressure family.

The shortest read is:

\[
\text{operational demands}
\rightarrow
\text{typed invariants}
\rightarrow
\text{admitted pressures}
\rightarrow
\text{violation witnesses}
\rightarrow
\text{risk categories}
\rightarrow
\text{typed evidence readout}
\rightarrow
\text{closure receipt}
\]

The governing distinction is:

\[
\boxed{\text{invariant} = \text{protected operational region}}
\]

\[
\boxed{\text{risk} = \text{reachable route out of that region}}
\]

Risk categories are quotient classes over risks. They organize risk; they do not create or erase it.

## Cycle surfaces

Start with `START_HERE.md` for the minimum public workflow.

### Cycle 0001

- `notes/RISK_ANALYSIS_CYCLE_0001_CONTRACT_v0_1.md` — execution contract
- `theory/ON_RISK_AS_RECOVERABLE_OPERATIONAL_INVARIANT_VIOLATION_v0_1.md` — theorem and proof
- `theory/ON_RISK_AS_RECOVERABLE_OPERATIONAL_INVARIANT_VIOLATION_v0_1.json` — machine theorem object
- `schemas/risk_invariant_pack_schema_v0_1.json` — typed input schema
- `examples/monthly_payment_viability/invariant_pack.json` — domain-bound example
- `runner/run_risk_analysis_cycle_0001_v0_1.py` — PIE projection and validation runner
- `runs/cycle_0001/` — script-owned factual descendants
- `research/cycle_0001/RISK_ANALYSIS_CYCLE_0001_RECEIPT_v0_1.md` — audited cycle receipt

### Cycle 0002

- `notes/RISK_ANALYSIS_CYCLE_0002_REFINEMENT_CONTRACT_v0_1.md` — minimum-bedrock refinement contract
- `theory/ON_THE_MINIMUM_BEDROCK_FOR_UNIVERSAL_OPERATIONAL_RISK_v0_1.md` — refined theorem
- `schemas/risk_invariant_pack_schema_v0_2.json` — dependency and compound-pressure input contract
- `examples/community_water_service/invariant_pack.json` — structurally different replay domain
- `runner/run_risk_analysis_cycle_0002_v0_1.py` — cross-domain refinement runner
- `runs/cycle_0002/` — Cycle 0002 factual descendants
- `research/cycle_0002/RISK_ANALYSIS_CYCLE_0002_RECEIPT_v0_1.md` — audited refinement receipt

### Cycle 0003

- `notes/RISK_ANALYSIS_CYCLE_0003_EVIDENCE_CONTRACT_v0_1.md` — evidence-admission contract
- `theory/ON_EVIDENCE_AS_A_NON_CREATIVE_RISK_READOUT_v0_1.md` — non-creative evidence theorem
- `schemas/risk_invariant_pack_schema_v0_3.json` — evidence and provenance input contract
- `examples/controlled_access_service/invariant_pack.json` — Boolean and categorical replay domain
- `runner/run_risk_analysis_cycle_0003_v0_1.py` — evidence projection and corruption-control runner
- `runs/cycle_0003/` — Cycle 0003 factual descendants
- `research/cycle_0003/RISK_ANALYSIS_CYCLE_0003_RECEIPT_v0_1.md` — audited evidence receipt

### Cycle 0004

- `notes/RISK_ANALYSIS_CYCLE_0004_LIKELIHOOD_ADAPTER_CONTRACT_v0_1.md` — typed likelihood-route contract
- `theory/ON_LIKELIHOOD_AS_A_TYPED_NON_ERASING_CALIBRATION_FAMILY_v0_1.md` — calibration-family theorem
- `schemas/risk_likelihood_adapter_registry_schema_v0_1.json` — likelihood registry schema
- `examples/controlled_access_service/likelihood_adapter_registry.json` — four-class adapter example
- `runner/run_risk_analysis_cycle_0004_v0_1.py` — likelihood projection and negative-control runner
- `runs/cycle_0004/` — Cycle 0004 factual descendants
- `research/cycle_0004/RISK_ANALYSIS_CYCLE_0004_RECEIPT_v0_1.md` — audited likelihood receipt

### Cycle 0005

- `notes/RISK_ANALYSIS_CYCLE_0005_EVIDENCE_CONFLICT_CONTRACT_v0_1.md` — conflict and adjudication contract
- `theory/ON_RECOVERABLE_RECONCILIATION_OF_CONFLICTING_OPERATIONAL_EVIDENCE_v0_1.md` — conflict theorem
- `schemas/risk_evidence_conflict_registry_schema_v0_1.json` — reconciliation registry schema
- `examples/controlled_access_service/conflicting_evidence_pack.json` — disagreeing-observer replay pack
- `examples/controlled_access_service/evidence_conflict_registry.json` — independent-adjudication route
- `runner/run_risk_analysis_cycle_0005_v0_1.py` — conflict projection and negative-control runner
- `runs/cycle_0005/` — Cycle 0005 factual descendants
- `research/cycle_0005/RISK_ANALYSIS_CYCLE_0005_RECEIPT_v0_1.md` — audited conflict receipt

### Cycle 0006

- `notes/RISK_ANALYSIS_CYCLE_0006_SET_PREDICATE_CONTRACT_v0_1.md` — generalized predicate contract
- `theory/ON_FINITE_SET_OPERATIONAL_INVARIANTS_AND_WITNESSED_RISK_BOUNDARIES_v0_1.md` — finite-set theorem
- `schemas/risk_invariant_pack_schema_v0_6.json` — scalar-plus-set input schema
- `examples/multi_label_service/invariant_pack.json` — three-relation multi-label replay
- `runner/run_risk_analysis_cycle_0006_v0_1.py` — generalized predicate and evidence runner
- `runs/cycle_0006/` — Cycle 0006 factual descendants
- `research/cycle_0006/RISK_ANALYSIS_CYCLE_0006_RECEIPT_v0_1.md` — audited predicate receipt

### Cycle 0007

- `notes/RISK_ANALYSIS_CYCLE_0007_COMMON_CAUSE_CONTRACT_v0_1.md` — common-cause admission contract
- `theory/ON_COMMON_CAUSE_ANCESTRY_AND_THE_OBSTRUCTION_TO_DEFAULT_FACTORIZATION_v0_1.md` — common-cause theorem
- `schemas/risk_common_cause_registry_schema_v0_1.json` — cause, control, and shared-dependency schema
- `examples/controlled_access_service/common_cause_registry.json` — shared-platform replay registry
- `runner/run_risk_analysis_cycle_0007_v0_1.py` — common-cause projection and corruption-control runner
- `runs/cycle_0007/` — Cycle 0007 factual descendants
- `research/cycle_0007/RISK_ANALYSIS_CYCLE_0007_RECEIPT_v0_1.md` — audited common-cause receipt

### Cycle 0008

- `notes/RISK_ANALYSIS_CYCLE_0008_SELF_DESCRIPTION_REORGANIZATION_CONTRACT_v0_1.md` — self-description and reorganization contract
- `theory/ON_UNIVERSAL_RISK_ANALYSIS_AS_RECOVERABLE_RUNTIME_CLOSURE_v0_1.md` — universal runtime-closure theorem
- `schemas/risk_analysis_self_description_schema_v0_1.json` — self-description input schema
- `examples/self_description/risk_analysis_self_description.json` — canonical operator description and seven-cycle witness map
- `runner/run_risk_analysis_cycle_0008_v0_1.py` — owner recovery, fixed-point replay, and overclaim controls
- `runs/cycle_0008/` — Cycle 0008 factual descendants
- `research/cycle_0008/RISK_ANALYSIS_CYCLE_0008_RECEIPT_v0_1.md` — audited self-description receipt

### Cycle 0009

- `theory/ON_DOMAIN_INSTANTIATION_AS_OPERATOR_CONSERVING_RISK_PROJECTION_v0_1.md` — cross-domain instantiation theorem
- `schemas/risk_domain_instantiation_pack_schema_v0_9.json` — domain pack schema
- `examples/cbrn_hazmat_medical_mission/` — responder health, exposure, and mission-hazard instantiation
- `examples/eib_university_campus/` — EIB-financed campus delivery instantiation
- `examples/earth_observation_small_satellite/` — selected third domain
- `runner/run_risk_analysis_cycle_0009_v0_1.py` — operator-conservation and corruption-control runner
- `runs/cycle_0009/` — three generated domain catalogs
- `research/cycle_0009/RISK_ANALYSIS_CYCLE_0009_RECEIPT_v0_1.md` — audited domain-instantiation receipt

### Cycle 0010

- `notes/RISK_ANALYSIS_CYCLE_0010_INVARIANT_DERIVED_INPUT_FORM_CONTRACT_v0_1.md` — seat-derivation contract
- `theory/ON_MISSING_SEATS_AS_DERIVED_INPUT_OBLIGATIONS_OF_OPERATIONAL_INVARIANTS_v0_1.md` — input-obligation theorem
- `forms/GENERIC_RISK_INSTANCE_INPUT_FORM_v0_1.md` — human-readable generic form
- `forms/generic_risk_instance_form_rules_v0_1.json` — executable generic rule pack
- `schemas/risk_instance_input_form_schema_v0_1.json` — generated form schema
- `runner/run_risk_analysis_cycle_0010_v0_1.py` — form derivation and corruption controls
- `runs/cycle_0010/clean/*/QUICK_START_INPUT_FORM.md` — compressed domain intake forms
- `runs/cycle_0010/clean/*/INSTANCE_INPUT_FORM.md` — complete detailed forms
- `research/cycle_0010/RISK_ANALYSIS_CYCLE_0010_RECEIPT_v0_1.md` — audited form-generation receipt

## Run

From this folder:

```powershell
python .\runner\run_risk_analysis_cycle_0001_v0_1.py
python .\runner\run_risk_analysis_cycle_0002_v0_1.py
python .\runner\run_risk_analysis_cycle_0003_v0_1.py
python .\runner\run_risk_analysis_cycle_0004_v0_1.py
python .\runner\run_risk_analysis_cycle_0005_v0_1.py
python .\runner\run_risk_analysis_cycle_0006_v0_1.py
python .\runner\run_risk_analysis_cycle_0007_v0_1.py
python .\runner\run_risk_analysis_cycle_0008_v0_1.py
python .\runner\run_risk_analysis_cycle_0009_v0_1.py
python .\runner\run_risk_analysis_cycle_0010_v0_1.py
```

The clean route must close as `ACCEPTED` or `ACCEPTED_WITH_RESIDUE`. The deliberately corrupted ancestry route must close as `REJECTED`.

## Scope boundary

These cycles derive **possible risk structure**, admit typed evidence, and execute declared likelihood adapters without imposing one universal measure.

Probability requires an admitted model with explicit scope, horizon, conditioning, and provenance. Empirical rates, scenario weights, and ordinal classes remain distinct from probability and from one another.

A declared shared ancestor prevents automatic multiplication of marginal likelihoods. It does not, by itself, prove statistical dependence or provide a joint probability model.
