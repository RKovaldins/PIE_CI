# Main Tool Surface v0.10

This extends v0.9 with the CounterfactualAuthorityMaintenance owner.

## New core owner

    lawful candidate set
    -> separate structural argmin (MUST) from intrinsic argmax (WANT)
    -> bind selector provenance and declared authority
    -> align declared gauges through tau
    -> compare recovered face, emitted face, and independent world return
    -> preserve rank-deficient ORs
    -> correct syndrome and refresh on schedule
    -> certify only on the world-discriminable subspace
    -> return every unresolved face as residue

The generic core never names a particular learned model or domain as truth.
Generators emit pathology-capable faces; the warden is deterministic and separate;
only an independent world witness can increase evidentiary rank.

Owner:

- `operators/pie_main_operator_v1_14.py`
- `core/TYPED_OPERATOR_RING_v0_34_EPOCH_13_COUNTERFACTUAL_AUTHORITY_MAINTENANCE_CANDIDATE.txt`

Executable runtime:

- `tools/run_counterfactual_authority_maintenance_v0_1.py`

Core update:

- `tools/compile_counterfactual_authority_core_update_package_v0_1.py`
- `tools/run_counterfactual_authority_core_update_audit_v0_1.py`
- `tools/run_counterfactual_authority_perturbation_v0_1.py`
- `tools/run_counterfactual_authority_monitor_v0_1.py`
- `orchestrator/run_counterfactual_authority_core_update_sequence_v0_1.py`
- `tools/tests/test_counterfactual_authority_maintenance_v0_1.py`

## Fin binding carried by the update

- `Q_sys`: a custom Qwen trained on PIE system/history.
- `Q_dom`: a custom Qwen trained on the Factorio domain.
- The checkpoints and training manifests remain separate.
- `Q_sys/Q_dom` is the generator axis; `MUST/WANT` is the authority axis.
- PIE is the deterministic warden; Factorio is the independent world.
- This core update does not fabricate or train either checkpoint.

## Closure

The update is seated with residue only when its candidate audit, eleven matched
member-deletion perturbations, and changing-sequence monitor all pass.  Live
training/binding of the two custom Qwens and a live Factorio world cut remain
explicit downstream obligations.
