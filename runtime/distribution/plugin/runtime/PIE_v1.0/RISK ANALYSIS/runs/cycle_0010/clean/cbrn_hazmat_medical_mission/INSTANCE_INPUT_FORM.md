# Instance Input Form — CBRN defence or hazardous-material mission medical risk analysis

Form ID: `risk_instance_input_form__cbrn_hazmat_medical_mission_v0_1`

First incomplete stage: `EXACT_RISK_DERIVATION`

A field is complete only with an answer, accountable authority, provenance, and effective date or version.

## Declared domain inputs

| Input | What must be supplied | Referencing invariants |
|---|---|---|
| `agent_specific_exposure_limits` | Supply and authorize: applicable IDLH, OEL, AEGL, dose constraint, contamination, or mission-authority limits with averaging time | agent_specific_exposure_within_authorized_limit, radiological_monitoring_and_dose_record_current, respiratory_and_skin_protection_compatible |
| `atmosphere_and_plume_measurements` | Supply and authorize: oxygen, airborne concentration, radiation field, contamination, meteorology, and plume or dispersion measurements | agent_specific_exposure_within_authorized_limit, pre_entry_hazard_characterization_complete, radiological_monitoring_and_dose_record_current |
| `decontamination_protocol_and_compatibility` | Supply and authorize: agent-specific gross and technical decontamination method, materials compatibility, runoff control, and emergency exceptions | casualty_care_and_transfer_contamination_safe, contamination_control_zones_preserved |
| `incident_agent_and_hazard_identity` | Supply and authorize: identified or bounded chemical, biological, radiological, nuclear, oxygen-deficiency, fire, explosion, and physical hazards | contamination_control_zones_preserved, pre_entry_hazard_characterization_complete, radiological_monitoring_and_dose_record_current, respiratory_and_skin_protection_compatible |
| `local_command_and_legal_authority` | Supply and authorize: incident command, occupational law, radiation authority, responder competence, and medical direction applicable to the mission | pre_entry_hazard_characterization_complete, team_accountability_buddy_and_escape_available |
| `medical_treatment_and_countermeasure_plan` | Supply and authorize: agent-specific triage, antidote or countermeasure authority, receiving facility, transport, consultation, and surveillance plan | casualty_care_and_transfer_contamination_safe |
| `mission_entry_profile` | Supply and authorize: task, location, duration, work rate, team composition, escape route, and communications plan | agent_specific_exposure_within_authorized_limit, pre_entry_hazard_characterization_complete, responder_fitness_and_rehabilitation_maintained, team_accountability_buddy_and_escape_available |
| `ppe_ensemble_compatibility` | Supply and authorize: approved complete respirator and protective-clothing ensemble, fit, breakthrough or permeation limits, maintenance, and user limitations | respiratory_and_skin_protection_compatible |
| `responder_medical_clearance_and_rehab_limits` | Supply and authorize: role-specific medical clearance, heat and exertion limits, hydration, work-rest, symptom, and rehabilitation criteria | responder_fitness_and_rehabilitation_maintained |

## Domain-wide seats

### competent_authority — `EXACT_RISK_DERIVATION`

Which accountable organization and competent authorities approve the domain binding and invariant family?

- Answer:
- Accountable authority:
- Provenance:
- Effective date/version:

### consequence_comparison_scale — `CONSEQUENCE_AND_PRIORITY`

Which impact dimensions, scales, comparisons, and aggregation rules are authorized?

- Answer:
- Accountable authority:
- Provenance:
- Effective date/version:

### decision_and_acceptance_rule — `DECISION_AUTHORIZATION`

Who may accept, reject, escalate, or defer risk, under what appetite and review rule?

- Answer:
- Accountable authority:
- Provenance:
- Effective date/version:

### exact_domain_boundary — `EXACT_RISK_DERIVATION`

What exact operation, assets, people, places, phases, and exclusions define this instance?

- Answer:
- Accountable authority:
- Provenance:
- Effective date/version:

### likelihood_measure_model — `LIKELIHOOD_CALIBRATION`

Which likelihood kind, conditioning, horizon, data, assumptions, uncertainty, and validity domain are authorized?

- Answer:
- Accountable authority:
- Provenance:
- Effective date/version:

### live_evidence_contract — `CURRENT_STATE_OBSERVATION`

Which live records are admitted, with source, method, unit, scope, timestamp, freshness, and transformation chain?

- Answer:
- Accountable authority:
- Provenance:
- Effective date/version:

### monitoring_and_reanalysis_rule — `MONITORING_AND_UPDATE`

What cadence, trigger, evidence-expiry, change-control, and reanalysis rules keep the instance current?

- Answer:
- Accountable authority:
- Provenance:
- Effective date/version:

## Invariant cards

### `agent_specific_exposure_within_authorized_limit`

Measured or conservatively projected external and internal exposure remains within the agent-specific authorized limit and averaging time for the assigned responder role.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For agent_specific_exposure_within_authorized_limit, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For agent_specific_exposure_within_authorized_limit, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For agent_specific_exposure_within_authorized_limit, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For agent_specific_exposure_within_authorized_limit, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For agent_specific_exposure_within_authorized_limit, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For agent_specific_exposure_within_authorized_limit, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For agent_specific_exposure_within_authorized_limit, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `casualty_care_and_transfer_contamination_safe`

Life-saving care, gross decontamination, packaging, transport, receiving-facility warning, and agent-specific medical direction remain coordinated without preventable treatment delay or secondary exposure.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For casualty_care_and_transfer_contamination_safe, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For casualty_care_and_transfer_contamination_safe, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For casualty_care_and_transfer_contamination_safe, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For casualty_care_and_transfer_contamination_safe, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For casualty_care_and_transfer_contamination_safe, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For casualty_care_and_transfer_contamination_safe, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For casualty_care_and_transfer_contamination_safe, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `contamination_control_zones_preserved`

Personnel, casualties, samples, equipment, waste, and runoff cross zone boundaries only through the declared contamination-control and decontamination route.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For contamination_control_zones_preserved, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For contamination_control_zones_preserved, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For contamination_control_zones_preserved, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For contamination_control_zones_preserved, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For contamination_control_zones_preserved, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For contamination_control_zones_preserved, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For contamination_control_zones_preserved, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `pre_entry_hazard_characterization_complete`

No hot-zone task begins until the hazard family, atmosphere, physical hazards, zones, escape conditions, and uncertainty are characterized to the incident command's declared entry standard.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For pre_entry_hazard_characterization_complete, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For pre_entry_hazard_characterization_complete, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For pre_entry_hazard_characterization_complete, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For pre_entry_hazard_characterization_complete, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For pre_entry_hazard_characterization_complete, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For pre_entry_hazard_characterization_complete, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For pre_entry_hazard_characterization_complete, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `radiological_monitoring_and_dose_record_current`

When a radiological hazard is possible, field monitoring, personal monitoring, contamination checks, dose projection, and dose records remain current and attributable to each worker and task.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiological_monitoring_and_dose_record_current, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For radiological_monitoring_and_dose_record_current, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiological_monitoring_and_dose_record_current, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For radiological_monitoring_and_dose_record_current, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiological_monitoring_and_dose_record_current, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiological_monitoring_and_dose_record_current, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiological_monitoring_and_dose_record_current, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `respiratory_and_skin_protection_compatible`

The complete respiratory, dermal, ocular, and mucosal protection ensemble must remain approved and compatible with the identified hazard, atmosphere, task, and duration.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For respiratory_and_skin_protection_compatible, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For respiratory_and_skin_protection_compatible, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For respiratory_and_skin_protection_compatible, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For respiratory_and_skin_protection_compatible, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For respiratory_and_skin_protection_compatible, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For respiratory_and_skin_protection_compatible, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For respiratory_and_skin_protection_compatible, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `responder_fitness_and_rehabilitation_maintained`

Each responder remains medically cleared for the assigned task and within the authorized physiological workload, symptom, hydration, and rehabilitation boundaries.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For responder_fitness_and_rehabilitation_maintained, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For responder_fitness_and_rehabilitation_maintained, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For responder_fitness_and_rehabilitation_maintained, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For responder_fitness_and_rehabilitation_maintained, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For responder_fitness_and_rehabilitation_maintained, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For responder_fitness_and_rehabilitation_maintained, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For responder_fitness_and_rehabilitation_maintained, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `team_accountability_buddy_and_escape_available`

Every entry team remains accounted for, in an effective buddy configuration, in communication, and connected to a viable withdrawal or rescue route.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For team_accountability_buddy_and_escape_available, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For team_accountability_buddy_and_escape_available, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For team_accountability_buddy_and_escape_available, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For team_accountability_buddy_and_escape_available, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For team_accountability_buddy_and_escape_available, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For team_accountability_buddy_and_escape_available, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For team_accountability_buddy_and_escape_available, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

## Pressure-route cards

### `airborne_chemical_inhalation`

vapour, gas, aerosol, fume, or particulate reaches the breathing zone through an absent, unsuitable, exhausted, leaking, or incorrectly used respiratory barrier

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For airborne_chemical_inhalation, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For airborne_chemical_inhalation, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For airborne_chemical_inhalation, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For airborne_chemical_inhalation, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `biological_aerosol_droplet_contact_or_inoculation`

infectious material reaches a susceptible responder or care worker through airborne, droplet, contact, mucosal, ingestion, or percutaneous routes

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For biological_aerosol_droplet_contact_or_inoculation, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For biological_aerosol_droplet_contact_or_inoculation, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For biological_aerosol_droplet_contact_or_inoculation, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For biological_aerosol_droplet_contact_or_inoculation, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `chemical_dermal_or_ocular_contact`

liquid, aerosol, vapour, or contaminated surface reaches skin, eyes, or mucous membranes

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For chemical_dermal_or_ocular_contact, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For chemical_dermal_or_ocular_contact, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For chemical_dermal_or_ocular_contact, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For chemical_dermal_or_ocular_contact, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `command_communications_or_buddy_loss`

accountability, communications, warning, buddy assistance, rescue readiness, or command authorization becomes unavailable

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For command_communications_or_buddy_loss, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For command_communications_or_buddy_loss, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For command_communications_or_buddy_loss, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For command_communications_or_buddy_loss, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `decontamination_delay_failure_or_incompatibility`

decontamination is delayed, incomplete, chemically incompatible, physically injurious, or unavailable

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For decontamination_delay_failure_or_incompatibility, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For decontamination_delay_failure_or_incompatibility, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For decontamination_delay_failure_or_incompatibility, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For decontamination_delay_failure_or_incompatibility, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `delayed_or_unrecognized_exposure_effect`

latency, nonspecific symptoms, missing dosimetry, absent exposure record, or incomplete agent identification delays recognition and follow-up

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For delayed_or_unrecognized_exposure_effect, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For delayed_or_unrecognized_exposure_effect, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For delayed_or_unrecognized_exposure_effect, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For delayed_or_unrecognized_exposure_effect, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `external_ionizing_radiation_field`

responders accumulate external radiation dose from a source or contaminated environment

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For external_ionizing_radiation_field, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For external_ionizing_radiation_field, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For external_ionizing_radiation_field, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For external_ionizing_radiation_field, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `physical_scene_hazard`

fire, explosion, structural instability, confined space, sharp debris, noise, poor visibility, vehicle movement, or violence coexists with contamination

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For physical_scene_hazard, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For physical_scene_hazard, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For physical_scene_hazard, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For physical_scene_hazard, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `ppe_amplified_heat_and_exertion`

protective clothing, respirator burden, environmental heat, work rate, dehydration, and limited cooling combine

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For ppe_amplified_heat_and_exertion, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For ppe_amplified_heat_and_exertion, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For ppe_amplified_heat_and_exertion, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For ppe_amplified_heat_and_exertion, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `ppe_breach_or_configuration_error`

a tear, seal failure, incompatible component, depleted air supply, wrong cartridge, poor fit, or donning error defeats the protection ensemble

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For ppe_breach_or_configuration_error, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For ppe_breach_or_configuration_error, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For ppe_breach_or_configuration_error, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For ppe_breach_or_configuration_error, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `radioactive_material_internal_contamination`

radioactive particulate or liquid enters the body or remains on skin and equipment

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radioactive_material_internal_contamination, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For radioactive_material_internal_contamination, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radioactive_material_internal_contamination, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radioactive_material_internal_contamination, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `unknown_or_changing_idlh_atmosphere`

oxygen, concentration, fire, or toxic atmosphere becomes unknown, oxygen deficient, or immediately dangerous during entry

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For unknown_or_changing_idlh_atmosphere, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For unknown_or_changing_idlh_atmosphere, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For unknown_or_changing_idlh_atmosphere, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For unknown_or_changing_idlh_atmosphere, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `zone_or_transfer_boundary_failure`

people, vehicles, equipment, samples, or information bypass the declared hot-warm-cold and medical-transfer sequence

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For zone_or_transfer_boundary_failure, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For zone_or_transfer_boundary_failure, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For zone_or_transfer_boundary_failure, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For zone_or_transfer_boundary_failure, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

## Control cards

### `approved_ppe_program`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For approved_ppe_program, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For approved_ppe_program, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For approved_ppe_program, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `decontamination_and_receiving_facility_interface`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For decontamination_and_receiving_facility_interface, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For decontamination_and_receiving_facility_interface, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For decontamination_and_receiving_facility_interface, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `hazard_monitoring_and_zone_control`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For hazard_monitoring_and_zone_control, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For hazard_monitoring_and_zone_control, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For hazard_monitoring_and_zone_control, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `incident_command_entry_gate`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For incident_command_entry_gate, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For incident_command_entry_gate, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For incident_command_entry_gate, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `responder_rehab_and_medical_surveillance`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For responder_rehab_and_medical_surveillance, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For responder_rehab_and_medical_surveillance, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For responder_rehab_and_medical_surveillance, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

## Common-cause cards

### `loss_of_hazard_picture`

- **activation_and_descendant_reach** (`EXACT_RISK_DERIVATION`): For loss_of_hazard_picture, what activates the cause and how does it reach every declared descendant pressure?
  - Answer:
  - Authority / provenance / version:
- **joint_likelihood_model** (`LIKELIHOOD_CALIBRATION`): For loss_of_hazard_picture, what joint or conditional model, if any, authorizes aggregation across descendants?
  - Answer:
  - Authority / provenance / version:
- **shared_dependency_and_blindness** (`CONTROL_EFFECTIVENESS`): For loss_of_hazard_picture, which controls, evidence sources, or resources are jointly exposed?
  - Answer:
  - Authority / provenance / version:

### `mission_command_and_communications_failure`

- **activation_and_descendant_reach** (`EXACT_RISK_DERIVATION`): For mission_command_and_communications_failure, what activates the cause and how does it reach every declared descendant pressure?
  - Answer:
  - Authority / provenance / version:
- **joint_likelihood_model** (`LIKELIHOOD_CALIBRATION`): For mission_command_and_communications_failure, what joint or conditional model, if any, authorizes aggregation across descendants?
  - Answer:
  - Authority / provenance / version:
- **shared_dependency_and_blindness** (`CONTROL_EFFECTIVENESS`): For mission_command_and_communications_failure, which controls, evidence sources, or resources are jointly exposed?
  - Answer:
  - Authority / provenance / version:

