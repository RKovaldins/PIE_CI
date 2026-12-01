# Instance Input Form — Earth-observation small-satellite development, launch, operations, and disposal mission

Form ID: `risk_instance_input_form__earth_observation_small_satellite_v0_1`

First incomplete stage: `EXACT_RISK_DERIVATION`

A field is complete only with an answer, accountable authority, provenance, and effective date or version.

## Declared domain inputs

| Input | What must be supplied | Referencing invariants |
|---|---|---|
| `adcs_navigation_and_safe_mode_design` | Supply and authorize: sensors, actuators, momentum management, detumble, pointing, ephemeris, fault detection, safe attitude, and recovery authority | attitude_navigation_and_safe_recovery_available, power_energy_balance_and_battery_safety_maintained, thermal_limits_maintained |
| `communications_and_ground_segment_budget` | Supply and authorize: spectrum, link budgets, antennas, pointing, ground-station access, contact plan, command authentication, data security, and outage recovery | command_telemetry_and_payload_data_chain_available, debris_mitigation_disposal_and_passivation_capability_preserved, flight_software_and_command_authority_integrity_preserved |
| `debris_disposal_and_passivation_plan` | Supply and authorize: applicable disposal deadline and success target, manoeuvre capability, reserve, passivation, design for demise or controlled re-entry, and compliance verification | debris_mitigation_disposal_and_passivation_capability_preserved |
| `mass_volume_and_mechanical_budgets` | Supply and authorize: launch-interface limits, margins, centre of mass, inertia, loads, vibration, shock, deployment, and structural verification | launch_interface_and_structural_limits_met |
| `mission_objectives_and_success_criteria` | Supply and authorize: observation products, coverage, resolution, latency, availability, lifetime, minimum success, and loss criteria | command_telemetry_and_payload_data_chain_available, mission_requirements_and_configuration_recoverable |
| `orbit_launch_and_regulatory_baseline` | Supply and authorize: target orbit, launch provider and interface, licensing, spectrum, registration, conjunction process, and applicable debris and re-entry obligations | debris_mitigation_disposal_and_passivation_capability_preserved, launch_interface_and_structural_limits_met |
| `power_energy_and_battery_budget` | Supply and authorize: generation, storage, degradation, eclipse, peak loads, safe mode, depth of discharge, margins, and load shedding | debris_mitigation_disposal_and_passivation_capability_preserved, power_energy_balance_and_battery_safety_maintained, thermal_limits_maintained |
| `radiation_environment_and_parts_assurance` | Supply and authorize: mission radiation environment, total dose, displacement damage, single-event effects, shielding, parts criticality, and assurance controls | radiation_and_parts_dependability_basis_preserved |
| `software_configuration_and_verification_baseline` | Supply and authorize: flight and ground software requirements, configuration, tests, autonomy, time, command validation, update and rollback, and fault management | attitude_navigation_and_safe_recovery_available, command_telemetry_and_payload_data_chain_available, flight_software_and_command_authority_integrity_preserved, mission_requirements_and_configuration_recoverable, radiation_and_parts_dependability_basis_preserved |
| `supplier_test_and_acceptance_evidence` | Supply and authorize: supplier controls, critical items, parts traceability, analyses, environmental tests, software tests, nonconformance closure, reviews, and waivers | launch_interface_and_structural_limits_met, mission_requirements_and_configuration_recoverable, radiation_and_parts_dependability_basis_preserved |
| `thermal_environment_model_and_limits` | Supply and authorize: hot and cold cases, component limits, heater and radiator capacity, attitudes, eclipses, degradation, and test correlation | power_energy_balance_and_battery_safety_maintained, thermal_limits_maintained |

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

### `attitude_navigation_and_safe_recovery_available`

The spacecraft can determine and control attitude, detumble, maintain power and thermal safe attitudes, point payload and antennas, and recover from admitted faults.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For attitude_navigation_and_safe_recovery_available, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For attitude_navigation_and_safe_recovery_available, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For attitude_navigation_and_safe_recovery_available, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For attitude_navigation_and_safe_recovery_available, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For attitude_navigation_and_safe_recovery_available, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For attitude_navigation_and_safe_recovery_available, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For attitude_navigation_and_safe_recovery_available, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `command_telemetry_and_payload_data_chain_available`

Authenticated command, health telemetry, time, orbit data, ground contact, and payload-data delivery remain within the mission latency and integrity requirements.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For command_telemetry_and_payload_data_chain_available, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For command_telemetry_and_payload_data_chain_available, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For command_telemetry_and_payload_data_chain_available, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For command_telemetry_and_payload_data_chain_available, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For command_telemetry_and_payload_data_chain_available, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For command_telemetry_and_payload_data_chain_available, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For command_telemetry_and_payload_data_chain_available, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `debris_mitigation_disposal_and_passivation_capability_preserved`

The spacecraft retains the verified resources, command path, manoeuvre or natural-decay basis, passivation functions, and records needed to meet the applicable debris, disposal, and re-entry obligations.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For debris_mitigation_disposal_and_passivation_capability_preserved, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For debris_mitigation_disposal_and_passivation_capability_preserved, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For debris_mitigation_disposal_and_passivation_capability_preserved, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For debris_mitigation_disposal_and_passivation_capability_preserved, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For debris_mitigation_disposal_and_passivation_capability_preserved, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For debris_mitigation_disposal_and_passivation_capability_preserved, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For debris_mitigation_disposal_and_passivation_capability_preserved, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `flight_software_and_command_authority_integrity_preserved`

Only authenticated, validated, correctly sequenced commands and approved software configurations can change safety-critical spacecraft state, with tested fault containment and recovery.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For flight_software_and_command_authority_integrity_preserved, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For flight_software_and_command_authority_integrity_preserved, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For flight_software_and_command_authority_integrity_preserved, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For flight_software_and_command_authority_integrity_preserved, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For flight_software_and_command_authority_integrity_preserved, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For flight_software_and_command_authority_integrity_preserved, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For flight_software_and_command_authority_integrity_preserved, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `launch_interface_and_structural_limits_met`

Mass, volume, centre of mass, inertia, loads, vibration, shock, deployment, and mechanical interfaces remain within the launch provider's accepted limits with declared margins.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For launch_interface_and_structural_limits_met, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For launch_interface_and_structural_limits_met, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For launch_interface_and_structural_limits_met, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For launch_interface_and_structural_limits_met, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For launch_interface_and_structural_limits_met, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For launch_interface_and_structural_limits_met, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For launch_interface_and_structural_limits_met, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `mission_requirements_and_configuration_recoverable`

Mission success criteria, system requirements, interfaces, verification evidence, waivers, and as-flown configuration remain consistent and recoverable.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For mission_requirements_and_configuration_recoverable, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For mission_requirements_and_configuration_recoverable, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For mission_requirements_and_configuration_recoverable, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For mission_requirements_and_configuration_recoverable, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For mission_requirements_and_configuration_recoverable, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For mission_requirements_and_configuration_recoverable, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For mission_requirements_and_configuration_recoverable, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `power_energy_balance_and_battery_safety_maintained`

Generation, storage, distribution, margins, and safe-mode loads keep the spacecraft power-positive and the battery within its authorized state envelope in every required mission case.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For power_energy_balance_and_battery_safety_maintained, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For power_energy_balance_and_battery_safety_maintained, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For power_energy_balance_and_battery_safety_maintained, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For power_energy_balance_and_battery_safety_maintained, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For power_energy_balance_and_battery_safety_maintained, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For power_energy_balance_and_battery_safety_maintained, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For power_energy_balance_and_battery_safety_maintained, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `radiation_and_parts_dependability_basis_preserved`

Parts, shielding, architecture, fault handling, derating, critical-item controls, and test evidence remain adequate for the declared radiation environment and mission duration.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiation_and_parts_dependability_basis_preserved, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For radiation_and_parts_dependability_basis_preserved, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiation_and_parts_dependability_basis_preserved, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For radiation_and_parts_dependability_basis_preserved, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For radiation_and_parts_dependability_basis_preserved, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiation_and_parts_dependability_basis_preserved, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiation_and_parts_dependability_basis_preserved, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

### `thermal_limits_maintained`

All critical hardware remains inside qualified and operational temperature limits across required attitudes, eclipses, payload duty cycles, degradation, and safe mode.

- **consequence_definition** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For thermal_limits_maintained, what exact operational end state and affected parties follow from boundary crossing?
  - Answer:
  - Authority / provenance / version:
- **governing_authority** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For thermal_limits_maintained, who owns and approves the invariant, and which source, contract, standard, or decision authorizes it?
  - Answer:
  - Authority / provenance / version:
- **measurement_semantics** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For thermal_limits_maintained, what value type, unit, computation, tolerance, and boundary convention determine hold versus breach?
  - Answer:
  - Authority / provenance / version:
- **observation_contract** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For thermal_limits_maintained, which observations establish hold or breach, with what source, unit, scope, freshness, and provenance?
  - Answer:
  - Authority / provenance / version:
- **predicate_target** (`EXACT_RISK_DERIVATION`, `REQUIRED_UNSEATED`): For thermal_limits_maintained, what exact threshold, target value, allowed set, or required state must hold?
  - Answer:
  - Authority / provenance / version:
- **scope_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For thermal_limits_maintained, what exact assets, people, process, location, state, and phase are protected or excluded?
  - Answer:
  - Authority / provenance / version:
- **temporal_boundary** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For thermal_limits_maintained, over what instant, duration, averaging time, deadline, phase, or validity window must it hold?
  - Answer:
  - Authority / provenance / version:

## Pressure-route cards

### `attitude_determination_or_control_loss`

sensor, actuator, software, momentum, navigation, or configuration failure defeats attitude knowledge or control

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For attitude_determination_or_control_loss, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For attitude_determination_or_control_loss, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For attitude_determination_or_control_loss, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For attitude_determination_or_control_loss, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `communications_or_ground_segment_outage`

space link, spectrum authorization, ground station, network, key material, operations staffing, time, or ephemeris becomes unavailable or invalid

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For communications_or_ground_segment_outage, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For communications_or_ground_segment_outage, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For communications_or_ground_segment_outage, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For communications_or_ground_segment_outage, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `end_of_life_disposal_or_passivation_failure`

propulsion, power, communications, attitude, software, reserve, passivation, orbit prediction, or regulatory planning is unavailable at end of mission

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For end_of_life_disposal_or_passivation_failure, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For end_of_life_disposal_or_passivation_failure, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For end_of_life_disposal_or_passivation_failure, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For end_of_life_disposal_or_passivation_failure, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `flight_software_fault_or_invalid_command`

requirements, implementation, timing, autonomy, state machine, update, operator procedure, or command validation fails

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For flight_software_fault_or_invalid_command, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For flight_software_fault_or_invalid_command, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For flight_software_fault_or_invalid_command, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For flight_software_fault_or_invalid_command, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `launch_interface_or_environment_exceedance`

mass, mechanical interface, loads, vibration, shock, cleanliness, or launch environment exceeds the verified spacecraft envelope

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For launch_interface_or_environment_exceedance, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For launch_interface_or_environment_exceedance, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For launch_interface_or_environment_exceedance, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For launch_interface_or_environment_exceedance, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `orbital_collision_or_conjunction_response_failure`

debris environment, tracking uncertainty, communication delay, propulsion, decision authority, or manoeuvre planning prevents an adequate conjunction response

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For orbital_collision_or_conjunction_response_failure, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For orbital_collision_or_conjunction_response_failure, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For orbital_collision_or_conjunction_response_failure, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For orbital_collision_or_conjunction_response_failure, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `payload_or_data_product_failure`

payload hardware, calibration, pointing, timing, processing, storage, downlink, or ground pipeline fails the mission product requirements

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For payload_or_data_product_failure, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For payload_or_data_product_failure, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For payload_or_data_product_failure, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For payload_or_data_product_failure, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `power_negative_energy_cycle`

generation, pointing, eclipse, degradation, battery capacity, or loads create a repeated energy deficit

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For power_negative_energy_cycle, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For power_negative_energy_cycle, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For power_negative_energy_cycle, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For power_negative_energy_cycle, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `radiation_degradation_or_single_event_effect`

total ionizing dose, displacement damage, charging, or a single-event effect exceeds the parts and architectural protection basis

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiation_degradation_or_single_event_effect, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For radiation_degradation_or_single_event_effect, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiation_degradation_or_single_event_effect, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For radiation_degradation_or_single_event_effect, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `separation_or_deployment_failure`

spacecraft separation, antenna, solar array, cover, or other deployment fails or leaves an unsafe state

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For separation_or_deployment_failure, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For separation_or_deployment_failure, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For separation_or_deployment_failure, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For separation_or_deployment_failure, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `supplier_critical_item_or_configuration_escape`

a supplier, part, material, process, software item, nonconformance, waiver, counterfeit, or configuration discrepancy escapes assurance

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For supplier_critical_item_or_configuration_escape, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For supplier_critical_item_or_configuration_escape, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For supplier_critical_item_or_configuration_escape, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For supplier_critical_item_or_configuration_escape, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

### `thermal_hot_or_cold_excursion`

attitude, eclipse, payload duty, heater failure, radiator condition, degradation, or model error drives hardware outside its qualified temperature envelope

- **activation_conditions** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For thermal_hot_or_cold_excursion, what event, state, threshold, or combination activates the pressure?
  - Answer:
  - Authority / provenance / version:
- **detection_evidence** (`CURRENT_STATE_OBSERVATION`, `REQUIRED_UNSEATED`): For thermal_hot_or_cold_excursion, what evidence detects activation, progression, or termination?
  - Answer:
  - Authority / provenance / version:
- **route_parameters** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For thermal_hot_or_cold_excursion, through what route does it travel and which parameters determine its reach and magnitude?
  - Answer:
  - Authority / provenance / version:
- **target_compatibility** (`EXACT_RISK_DERIVATION`, `PARTIAL_REQUIRES_CONFIRMATION`): For thermal_hot_or_cold_excursion, why can this route cross each named invariant boundary?
  - Answer:
  - Authority / provenance / version:

## Control cards

### `disposal_reserve_and_compliance_verification`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For disposal_reserve_and_compliance_verification, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For disposal_reserve_and_compliance_verification, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For disposal_reserve_and_compliance_verification, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `fault_detection_isolation_and_safe_mode`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For fault_detection_isolation_and_safe_mode, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For fault_detection_isolation_and_safe_mode, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For fault_detection_isolation_and_safe_mode, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `ground_segment_redundancy_and_command_security`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For ground_segment_redundancy_and_command_security, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For ground_segment_redundancy_and_command_security, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For ground_segment_redundancy_and_command_security, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `independent_verification_and_environmental_test`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For independent_verification_and_environmental_test, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For independent_verification_and_environmental_test, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For independent_verification_and_environmental_test, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `requirements_configuration_and_review_chain`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For requirements_configuration_and_review_chain, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For requirements_configuration_and_review_chain, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For requirements_configuration_and_review_chain, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

### `system_budget_and_margin_control`

- **dependency_and_common_cause** (`CONTROL_EFFECTIVENESS`): For system_budget_and_margin_control, which dependencies or common causes can disable or degrade it?
  - Answer:
  - Authority / provenance / version:
- **effectiveness_measure** (`CONTROL_EFFECTIVENESS`): For system_budget_and_margin_control, what measure and evidence establish effectiveness against each target pressure?
  - Answer:
  - Authority / provenance / version:
- **implementation_and_availability** (`CONTROL_EFFECTIVENESS`): For system_budget_and_margin_control, is the control implemented, available, correctly configured, and timely for each target pressure?
  - Answer:
  - Authority / provenance / version:

## Common-cause cards

### `configuration_and_verification_breakdown`

- **activation_and_descendant_reach** (`EXACT_RISK_DERIVATION`): For configuration_and_verification_breakdown, what activates the cause and how does it reach every declared descendant pressure?
  - Answer:
  - Authority / provenance / version:
- **joint_likelihood_model** (`LIKELIHOOD_CALIBRATION`): For configuration_and_verification_breakdown, what joint or conditional model, if any, authorizes aggregation across descendants?
  - Answer:
  - Authority / provenance / version:
- **shared_dependency_and_blindness** (`CONTROL_EFFECTIVENESS`): For configuration_and_verification_breakdown, which controls, evidence sources, or resources are jointly exposed?
  - Answer:
  - Authority / provenance / version:

### `loss_of_attitude_control`

- **activation_and_descendant_reach** (`EXACT_RISK_DERIVATION`): For loss_of_attitude_control, what activates the cause and how does it reach every declared descendant pressure?
  - Answer:
  - Authority / provenance / version:
- **joint_likelihood_model** (`LIKELIHOOD_CALIBRATION`): For loss_of_attitude_control, what joint or conditional model, if any, authorizes aggregation across descendants?
  - Answer:
  - Authority / provenance / version:
- **shared_dependency_and_blindness** (`CONTROL_EFFECTIVENESS`): For loss_of_attitude_control, which controls, evidence sources, or resources are jointly exposed?
  - Answer:
  - Authority / provenance / version:

### `radiation_or_space_weather_event`

- **activation_and_descendant_reach** (`EXACT_RISK_DERIVATION`): For radiation_or_space_weather_event, what activates the cause and how does it reach every declared descendant pressure?
  - Answer:
  - Authority / provenance / version:
- **joint_likelihood_model** (`LIKELIHOOD_CALIBRATION`): For radiation_or_space_weather_event, what joint or conditional model, if any, authorizes aggregation across descendants?
  - Answer:
  - Authority / provenance / version:
- **shared_dependency_and_blindness** (`CONTROL_EFFECTIVENESS`): For radiation_or_space_weather_event, which controls, evidence sources, or resources are jointly exposed?
  - Answer:
  - Authority / provenance / version:

