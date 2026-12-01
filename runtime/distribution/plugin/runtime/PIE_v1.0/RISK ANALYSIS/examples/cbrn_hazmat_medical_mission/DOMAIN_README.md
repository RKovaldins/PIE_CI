# CBRN / HazMat Mission Medical Risk Instantiation

This design-time pack derives 32 risk objects from 8 operational invariants and 13 pressure routes.

## Exposure and mission routes represented

- chemical inhalation, skin, eye, and mucosal exposure;
- biological aerosol, droplet, contact, ingestion, and percutaneous inoculation;
- external ionizing radiation and internal radioactive contamination;
- oxygen-deficient or otherwise IDLH atmosphere;
- PPE breach, component mismatch, breakthrough, and air-supply loss;
- PPE-amplified heat and exertion illness;
- failed, delayed, or incompatible decontamination;
- secondary contamination of responders, transport, care facilities, public, or environment;
- fire, explosion, collapse, confined-space, visibility, trauma, and vehicle hazards;
- command, communications, accountability, buddy, rescue, and escape failure;
- delayed recognition, missing dosimetry, and latent health effects.

## First operationalization gate

Seat the nine `REQUIRED_UNSEATED` inputs in `domain_instantiation.json`, beginning with agent/hazard identity, applicable exposure limits, atmosphere and plume measurements, task duration and work rate, approved PPE ensemble, responder medical limits, decontamination method, medical countermeasures, and governing authority.

No numerical entry, dose, treatment, PPE, or withdrawal decision is authorized by this pack alone.

## Generated result

- catalog: `runs/cycle_0009/clean/cbrn_hazmat_medical_mission/risk_catalog.json`
- validation: `runs/cycle_0009/clean/cbrn_hazmat_medical_mission/validation_receipt.json`

