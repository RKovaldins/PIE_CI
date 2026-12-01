from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


V2 = Path(__file__).resolve().parents[1]
V1 = V2.parent
WORKSPACE = V1.parent
PILE_ID = "epoch_5_theory_zoo_generative_structure_v0_1"
PILE_DIR = V2 / "piles" / PILE_ID
RUN_DIR = V2 / "runs" / "constraint_pile_workspace_v0_1"
EXECUTION_ORDER = [
    "intake",
    "admit",
    "attach",
    "intersect",
    "classify_fiber",
    "recover_minimal_basis",
    "compile",
    "execute",
    "bind",
    "perturb",
    "carry",
]


def digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            value.update(block)
    return value.hexdigest()


def dump(relative_path: str, value: dict[str, Any]) -> None:
    path = V2 / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write(relative_path: str, value: str) -> None:
    path = V2 / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


def source(
    source_id: str,
    path: Path,
    role: str,
    source_class: str,
    associated_epoch: str,
    interpretation_boundary: str,
    cited_location: str | None = None,
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "absolute_path": str(path.resolve()),
        "sha256": digest(path),
        "exists": path.is_file(),
        "role": role,
        "source_class": source_class,
        "associated_epoch": associated_epoch,
        "interpretation_boundary": interpretation_boundary,
        "cited_location": cited_location,
        "mutation_policy": "READ_ONLY_PROVENANCE",
    }


def resident(
    constraint_id: str,
    label: str,
    pressure: str,
    relation: str,
    scope: str,
    independence_family: str,
    source_ids: list[str],
    aptitudo: list[str],
    valentia: list[str],
    obligations: list[str],
    claim_class: str,
) -> dict[str, Any]:
    return {
        "id": constraint_id,
        "label": label,
        "pressure": pressure,
        "relation": relation,
        "scope": scope,
        "independence_family": independence_family,
        "source_ids": source_ids,
        "aptitudo": aptitudo,
        "valentia": valentia,
        "obligations": obligations,
        "claim_class": claim_class,
        "admission": "ADMITTED_AS_CONSTRUCTION_PRESSURE",
    }


def constituent(
    constituent_id: str,
    label: str,
    reference: str,
    source_contribution: str,
    pie_inference: str,
    user_cross_connection: str,
    attribution_boundary: str,
    maps_to_residents: list[str],
    maps_to_hyperedges: list[str],
    provenance_class: str,
) -> dict[str, Any]:
    return {
        "id": constituent_id,
        "label": label,
        "reference": reference,
        "source_contribution": source_contribution,
        "pie_inference": pie_inference,
        "user_cross_connection": user_cross_connection,
        "attribution_boundary": attribution_boundary,
        "maps_to_residents": maps_to_residents,
        "maps_to_hyperedges": maps_to_hyperedges,
        "provenance_class": provenance_class,
        "intake_status": "RECORDED_NOT_COMPILED_DIRECTLY",
    }


def main() -> int:
    now = datetime.now(timezone.utc).isoformat()
    grammar = V2 / "architecture" / "RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md"
    invariant_ceiling_packet = V2 / "provenance" / "intake" / "INVARIANT_CEILING_SYNTHESIS_PACKET_v0_1.md"
    action_seat_packet = V2 / "provenance" / "intake" / "ACTION_SEAT_INVERSE_VARIATIONAL_PACKET_v0_1.md"
    em_gravity_chat_excerpt = V2 / "provenance" / "intake" / "EM_GRAVITY_COUPLING_CLAUDE_CHAT_EXCERPT_v0_1.md"
    sources = [
        source(
            "epoch5_theory_zoo_v04",
            V1 / "EPOCH 5/runs/epoch_5_theory_zoo_expansion_v0_4/epoch_5_theory_zoo_expansion_v0_4.json",
            "historical parent",
            "PIE_RECEIPT",
            "EPOCH 5",
            "Establishes the theory-zoo comparison machinery; it does not itself state the enlarged pile.",
        ),
        source(
            "epoch5_lcdm_sm_hessian",
            V1 / "EPOCH 5/runs/epoch_5_lambdacdm_sm_response_hessian_v0_1/epoch_5_lambdacdm_sm_response_hessian_v0_1.json",
            "LambdaCDM and Standard Model cross-domain collision",
            "PIE_RECEIPT",
            "EPOCH 5",
            "Carries scoped discord; it does not license primitive collapse.",
        ),
        source(
            "epoch5_eddington_bridge",
            V1 / "EPOCH 5/runs/epoch_5_eddington_gr_jacobson_bridge_audit_v0_1/epoch_5_eddington_gr_jacobson_bridge_audit_v0_1.json",
            "Eddington/GR/Jacobson shared-readout ancestry",
            "PIE_RECEIPT",
            "EPOCH 5",
            "A shared Einstein face is not a shared primitive seat.",
        ),
        source(
            "epoch5_historical_thread",
            V1 / "EPOCH 5/runs/epoch_5_einstein_eddington_jacobson_historical_thread_v0_1/epoch_5_einstein_eddington_jacobson_historical_thread_v0_1.json",
            "historical unification ancestry",
            "PIE_RECEIPT",
            "EPOCH 5",
            "Preserves the distinction between historical pressure and current construction.",
        ),
        source(
            "epoch6_conservation_doodles",
            V1 / "EPOCH 6/runs/epoch_6_conservation_only_doodles_v0_1/epoch_6_conservation_only_doodles_v0_1.json",
            "conservation and variable-action import",
            "PIE_RECEIPT",
            "EPOCH 6",
            "Imported as Noether-pressure ancestry, not as a complete statement of Noether's work.",
        ),
        source(
            "rule30_recoverability",
            WORKSPACE / "rule30/RULE30_ALL_T_RECOVERABILITY_PROOF.md",
            "explicit trajectory and recoverability pressure",
            "LOCAL_RESEARCH_ARTIFACT",
            "PRE_EPOCH_IMPORT",
            "Used as a PIE-local Wolfram-pressure witness; compact rule and recoverable object do not erase execution.",
        ),
        source(
            "rule30_noether_edge",
            WORKSPACE / "rule30/rule30_noether_edge_perturbation_receipt_v0_1.json",
            "invariant-under-perturbation witness",
            "LOCAL_RESEARCH_RECEIPT",
            "PRE_EPOCH_IMPORT",
            "Local perturbation evidence only.",
        ),
        source(
            "ashby_design_for_a_brain",
            WORKSPACE / "lit/designforbrain00ashb.pdf",
            "adaptive organization and ultrastability ancestry",
            "EXTERNAL_LITERATURE",
            "EXTERNAL_IMPORT",
            "Ashby supplies adaptive-organization pressure, not PIE's receipt or compilation grammar.",
            "problem restatement p.70; The Ultrastable System, chapter 8",
        ),
        source(
            "einstein_steady_state_draft_analysis",
            WORKSPACE / "lit/Einsteins reservour.pdf",
            "matter-from-space reservoir ancestry",
            "EXTERNAL_LITERATURE",
            "EPOCH 5 IMPORT",
            "Historical candidate with a documented null-density flaw; used as source pressure, not accepted mechanism.",
            "abstract and analysis pp.1, 5-7",
        ),
        source(
            "lrd_correction_angle_manuscript",
            WORKSPACE / "LRD_correction_angle_evolution_summary.md",
            "specific evolving-object constraint family",
            "USER_MANUSCRIPT",
            "EPOCH 7 DESCENDANT IMPORT",
            "Phase ordering is a relationally derived coordinate; the reservoir-to-matter operator remains open.",
        ),
        source(
            "invariant_ceiling_synthesis_packet",
            invariant_ceiling_packet,
            "recursive self-audit and internal comparator pressure",
            "USER_SYNTHESIS_PACKET",
            "EPOCH 5 DESCENDANT IMPORT",
            "The invariant ceiling is admitted as a partitioned comparator and self-audit hypothesis, not as a universal theorem requiring a metaphysical exterior.",
        ),
        source(
            "action_seat_inverse_variational_packet",
            action_seat_packet,
            "unified-action and inverse-variational pressure",
            "USER_SYNTHESIS_PACKET",
            "EPOCH 5 DESCENDANT IMPORT",
            "The linguistic missing-S event is provenance only; it cannot derive S_G or count as a physical witness.",
        ),
        source(
            "v1_ten_body_return_v030",
            V1 / "candidates/ten_body_return_core_update_package_v0_1/ten_body_return_core_update_package_v0_1.json",
            "sweep parent: render, non-erasing transport, and hidden-return seat order",
            "PIE_CORE_UPDATE_PACKAGE",
            "EPOCH 13 PARENT IMPORT",
            "Supplies the seated return chart; it does not itself define the new carrier sweep.",
        ),
        source(
            "v1_conjugate_lanes_v031",
            V1 / "candidates/conjugate_operational_lanes_core_update_package_v0_1/conjugate_operational_lanes_core_update_package_v0_1.json",
            "sweep parent: conjugate operational lanes",
            "PIE_CORE_UPDATE_PACKAGE",
            "EPOCH 13 PARENT IMPORT",
            "Supplies complementary lane pressure; rank-changing similarity is rejected by the descendant audit.",
        ),
        source(
            "v1_self_projection_v032",
            V1 / "candidates/self_projection_primitive_core_update_package_v0_1/self_projection_primitive_core_update_package_v0_1.json",
            "sweep parent: moving self-projection primitive",
            "PIE_CORE_UPDATE_PACKAGE",
            "EPOCH 13 PARENT IMPORT",
            "Supplies projector motion; carrier motion remains a distinct descendant construction.",
        ),
        source(
            "v1_counterfactual_authority_v034",
            V1 / "candidates/counterfactual_authority_core_update_package_v0_1/counterfactual_authority_core_update_package_v0_1.json",
            "sweep parent: counterfactual authority and maintenance",
            "PIE_CORE_UPDATE_PACKAGE",
            "EPOCH 13 PARENT IMPORT",
            "Supplies the authority boundary for prediction and return; it does not certify the external axion candidate.",
        ),
        source(
            "v1_operator_v111",
            V1 / "operators/pie_main_operator_v1_11.py",
            "executable operator ancestry at v1.11",
            "PIE_OPERATOR_SOURCE",
            "EPOCH 13 PARENT IMPORT",
            "Executable ancestry only; later operators and receipts determine the active behavior.",
        ),
        source(
            "v1_operator_v112",
            V1 / "operators/pie_main_operator_v1_12.py",
            "executable operator ancestry at v1.12",
            "PIE_OPERATOR_SOURCE",
            "EPOCH 13 PARENT IMPORT",
            "Executable ancestry only; it supplies the moving-projector implementation surface.",
        ),
        source(
            "v1_operator_v114",
            V1 / "operators/pie_main_operator_v1_14.py",
            "executable operator ancestry at v1.14",
            "PIE_OPERATOR_SOURCE",
            "EPOCH 13 PARENT IMPORT",
            "Executable ancestry only; it does not promote the sweep experiment into core law.",
        ),
        source(
            "v2_sweep_transport_hypothesis_v01",
            V2 / "hypotheses/SWEEP_TRANSPORT_OPERATOR_v0_1.md",
            "active sweep/transport candidate construction",
            "PIE_V2_HYPOTHESIS",
            "EPOCH 13 DESCENDANT IMPORT",
            "The hypothesis defines the candidate construction and explicit residue; external readouts remain comparison faces.",
        ),
        source(
            "axion_hunter_terrestrial_magnetic_fields_2025",
            WORKSPACE / "lit/Hunting Axion Dark Matter Signatures in.pdf",
            "primary empirical predator: terrestrial-field hunt and retained 15.6250 Hz candidate",
            "EXTERNAL_LITERATURE",
            "EPOCH 5 DESCENDANT EXPERIMENTAL IMPORT",
            "The paper reports a retained search candidate at 15.6250 Hz with SNR 13.342; it does not establish axion origin or validate the sweep operator.",
            "Fig. 3 and candidate discussion; DOI 10.1093/ptep/ptaf136",
        ),
        source(
            "axion_terrestrial_field_theory_2026",
            WORKSPACE / "lit/Signature of Axion Dark Matter in.pdf",
            "theory descendant: terrestrial electromagnetic forward model and prediction surface",
            "EXTERNAL_LITERATURE",
            "EPOCH 5 DESCENDANT EXPERIMENTAL IMPORT",
            "The paper supplies a conditional axion-to-terrestrial-field signal model; it is not a detection and does not derive the PIE sweep construction.",
            "formulation and predictions; DOI 10.1093/ptep/ptag097",
        ),
        source(
            "axion_terrestrial_field_analysis_2026",
            WORKSPACE / "lit/Axion Dark Matter Search from Terrestrial.pdf",
            "analysis descendant: full candidate selection, veto limits, and retained candidate table",
            "EXTERNAL_LITERATURE",
            "EPOCH 5 DESCENDANT EXPERIMENTAL IMPORT",
            "The paper preserves 15.6250 Hz as the highest-SNR retained candidate after its stated filters while leaving instrumental, anthropogenic, and natural explanations unresolved.",
            "Table 3 and Fig. 5; DOI 10.1093/ptep/ptag108",
        ),
        source(
            "epoch5_lcdm_sm_hessian_v02_summary",
            V1 / "runs/epoch_5_lambdacdm_sm_response_hessian_v0_2/epoch_5_lambdacdm_sm_response_hessian_v0_2.json",
            "deeper LambdaCDM/Standard Model response-Hessian summary used in the EM-gravity experiment",
            "PIE_RECEIPT",
            "EPOCH 5 DESCENDANT IMPORT",
            "Preserves response-Hessian non-equivalence and scoped discord; it does not derive QCD or the later coupling synthesis.",
        ),
        source(
            "epoch5_lcdm_sm_hessian_v02_matrix",
            V1 / "runs/epoch_5_lambdacdm_sm_response_hessian_v0_2/lambdacdm_standard_model_response_hessian_v0_2.json",
            "exact v0.2 response-Hessian matrices and admitted comparison basis",
            "PIE_RECEIPT",
            "EPOCH 5 DESCENDANT IMPORT",
            "Supplies the source/readout coupled block, invariant carry seat, and quotient-label discord used to correct the pre-QCD surface.",
        ),
        source(
            "v2_sweep_lcdm_readout_v01",
            V2 / "runs/sweep_lcdm_readout_v0_1/SWEEP_LCDM_READOUT_LATEST_v0_1.json",
            "non-unique LambdaCDM readout of the frozen sweep carrier",
            "PIE_RUNTIME_RECEIPT",
            "EPOCH 13 DESCENDANT IMPORT",
            "Supplies the prior gravity/void readout face; it does not contain or anticipate the QCD coupling result.",
        ),
        source(
            "v2_theory_zoo_pile_spec_v01",
            V2 / "piles/epoch_5_theory_zoo_generative_structure_v0_1/PILE_SPEC_v0_1.json",
            "canonical K_cosmology and K_definite_readout resident definitions used by the coupling reconstruction",
            "PIE_CONSTRAINT_SPECIFICATION",
            "EPOCH 5 DESCENDANT IMPORT",
            "Supplies the actual resident contracts and source attachments; labels or training summaries cannot substitute for these definitions.",
        ),
        source(
            "v2_sweep_binding_v01",
            V2 / "core/sweep_transport_operator_binding_v0_1.json",
            "seated sweep carrier and immutable runtime-receipt bindings",
            "PIE_CORE_BINDING",
            "EPOCH 13 DESCENDANT IMPORT",
            "Supplies the carrier-side 11/60/1/60 coordinates; those coordinates do not author standard QCD physics.",
        ),
        source(
            "v2_candidate_relation_registry_v01",
            V2 / "natural_constants/registry/candidate_relation_registry_v0_1.json",
            "prior unseated grav_em_residual_law and its explicitly owed witnesses",
            "PIE_CANDIDATE_REGISTRY",
            "PIE V2 DESCENDANT IMPORT",
            "The numerical candidate is preserved as ancestry and recorded-not-graded; it is not the physical witness for the QCD lock-in.",
        ),
        source(
            "em_gravity_coupling_chat_excerpt_v01",
            em_gravity_chat_excerpt,
            "raw user-supplied chronology of the blind sweep experiment and its later QCD interpretation",
            "USER_SUPPLIED_EXPERIMENT_RECEIPT",
            "PIE V2 ACTIVE INQUIRY",
            "Records that the sweep result preceded QCD, which the user introduced later as an interpretive probe; it does not independently certify the stated physics.",
        ),
    ]
    missing = [entry["source_id"] for entry in sources if not entry["exists"]]
    if missing:
        raise RuntimeError(f"Missing constraint-pile sources: {missing}")

    contract = {
        "schema": "pie_v2_ratio_construendi_workspace_contract_v0_1",
        "normative": True,
        "grammar_path": str(grammar.resolve()),
        "grammar_sha256": digest(grammar),
        "active_inquiry_unit": "TYPED_CONSTRAINT_PILE",
        "workspace_roles": {
            "architecture": "normative grammars and machine-readable contracts",
            "core": "compiled operator forms and generator bindings",
            "geometry": "reusable geometric residents and audited descendants",
            "natural_constants": "readout residents, routes, witnesses, and residue",
            "theorems": "admitted law and evidence residents",
            "hypotheses": "unbound candidate realizations",
            "piles": "active inquiries and their typed cross-domain relations",
            "provenance": "immutable source identities and hashes",
            "runs": "append-only construction and perturbation history",
            "runtime": "downstream consumers of compiled forms; not construction authority",
        },
        "required_paths": [
            "piles/registry/constraint_pile_registry_v0_1.json",
            "piles/<pile_id>/PILE_SPEC_v0_1.json",
            "piles/<pile_id>/PILE_READ_v0_1.md",
            "piles/<pile_id>/CONSTITUENT_LEDGER_v0_1.json",
            "piles/<pile_id>/CONSTITUENT_LEDGER_v0_1.md",
            "runs/constraint_pile_factory_v0_1/<pile_id>/generation_NNNN_v0_1.json",
        ],
        "required_coordinates": [
            "unknown",
            "historical_parent_epoch",
            "construction_triad",
            "constituents",
            "residents",
            "hyperedges",
            "candidate_contract",
            "execution_order",
            "provenance",
            "residue",
        ],
        "execution_order": EXECUTION_ORDER,
        "admission_rule": "type + scope + provenance + independence family + at least one typed relation",
        "completion_rule": "evaluated candidate fiber + demanded resolution + bound witness + survived perturbation",
        "forbidden_promotions": [
            "topic folder to active inquiry",
            "intersection formula to discovered mechanism",
            "source hash to scientific witness",
            "shared readout to shared primitive",
            "compiled pressure to closure",
        ],
        "epoch_association_rule": "associate reconstruction with the Epoch whose machinery it refines; preserve later imports as descendants",
    }

    snapshot = {
        "schema": "pie_v2_constraint_pile_source_snapshot_v0_1",
        "generated_at": now,
        "historical_parent_epoch": "EPOCH 5",
        "historical_parent_work": "theory_zoo",
        "sources": sources,
        "missing_required_sources": missing,
    }

    residents = [
        resident(
            "K_conservation",
            "Noether pressure",
            "Identify admitted transformations that preserve the action and expose the corresponding conserved current or balance.",
            "PRESERVATION_UNDER_VARIATION",
            "action, transformations, conserved transport",
            "symmetry_conservation",
            ["epoch6_conservation_doodles", "rule30_noether_edge"],
            ["variation", "invariant_read", "current_or_balance"],
            ["conservation_gate", "parent_recovery", "invariant_transport"],
            ["declared_transformation_family", "action_invariance", "conserved_current_or_balance"],
            "ANCESTRAL_PRESSURE",
        ),
        resident(
            "K_computational_accounting",
            "Wolfram pressure",
            "Knowing a compact generator and its invariants does not erase the trajectory required to obtain or recover the readout.",
            "TRAJECTORY_REQUIRED",
            "generation, recovery, resource and step accounting",
            "computational_trajectory",
            ["rule30_recoverability"],
            ["generator", "trajectory", "readout"],
            ["execution_receipt", "resource_account", "no_shortcut_gate"],
            ["explicit_trajectory", "cost_or_step_receipt", "no_shortcut_promotion"],
            "ANCESTRAL_PRESSURE",
        ),
        resident(
            "K_adaptive_construction",
            "Ashby pressure",
            "When essential variables leave viable bounds, permit changes to the organization governing behavior and continue until a stable arrangement is found.",
            "ORGANIZATION_REFINEMENT_UNDER_FAILURE",
            "adaptive machinery and viable bounds",
            "adaptive_organization",
            ["ashby_design_for_a_brain"],
            ["essential_variables", "viable_bounds", "organization_change"],
            ["refinement_trigger", "stability_search", "self_reorganization"],
            ["essential_variables_declared", "viable_bounds", "organization_change_rule", "stability_test"],
            "ANCESTRAL_PRESSURE",
        ),
        resident(
            "K_constants",
            "Eddington unification potato diagnostic",
            "Seek common ancestry for constants while perturbing assumed numbers to detect target leakage and accidental construction.",
            "COMMON_ORIGIN_WITH_INPUT_LEAK_AUDIT",
            "natural constants and common generators",
            "constants_unification",
            ["epoch5_eddington_bridge", "epoch5_historical_thread"],
            ["constant_relations", "generator_candidates", "ablation"],
            ["common_origin_test", "target_leak_detection", "constant_route_perturbation"],
            ["common_generator", "constant_route_ablation", "assumed_number_audit"],
            "USER_DIAGNOSTIC_ON_HISTORICAL_ANCESTRY",
        ),
        resident(
            "K_source",
            "Einstein reservoir pressure",
            "Allow source supply from a spatial or vacuum reservoir only with an explicit conversion mechanism and two-sided conservation accounting.",
            "RESERVOIR_TO_MATTER_CONVERSION",
            "source entry, matter production, stress-energy exchange",
            "reservoir_source",
            ["einstein_steady_state_draft_analysis", "epoch5_historical_thread"],
            ["reservoir_state", "conversion_current", "matter_product"],
            ["Q_nu", "matter_typing", "two_sided_balance"],
            ["conversion_mechanism", "matter_product_typing", "matter_balance_Q_nu", "reservoir_balance_minus_Q_nu"],
            "HISTORICAL_PRESSURE_PLUS_PIE_REQUIREMENT",
        ),
        resident(
            "K_cosmology",
            "LambdaCDM challenge",
            "Test whether dark-matter and dark-energy roles require separate primitives or are distinct responses of shared structure without merging their obligations.",
            "DISTINCT_COSMOLOGICAL_ROLES",
            "clustering, lensing, expansion and inventory",
            "cosmological_response",
            [
                "epoch5_lcdm_sm_hessian",
                "axion_hunter_terrestrial_magnetic_fields_2025",
                "axion_terrestrial_field_theory_2026",
                "axion_terrestrial_field_analysis_2026",
            ],
            ["clustering", "lensing", "expansion"],
            ["role_separation", "shared_structure_test", "cosmological_readout"],
            ["clustering_obligation", "lensing_obligation", "expansion_obligation", "no_name_merge_discharge"],
            "USER_HYPOTHESIS_TO_TEST",
        ),
        resident(
            "K_particles",
            "Standard Model particle-zoo challenge",
            "Test whether species are generated modes or interaction classes while recovering their charges, spins, masses, and couplings rather than renaming the catalogue.",
            "GENERATED_MODE_RECOVERY",
            "particle classes and interactions",
            "particle_generation",
            ["epoch5_theory_zoo_v04", "epoch5_lcdm_sm_hessian"],
            ["species_classes", "interaction_classes", "mass_pattern"],
            ["mode_generation_test", "property_recovery", "interaction_recovery"],
            ["charge_recovery", "spin_recovery", "mass_pattern_recovery", "interaction_recovery", "no_arbitrary_mode_catalogue"],
            "USER_HYPOTHESIS_TO_TEST",
        ),
        resident(
            "K_LRD",
            "LRD manuscript constraint",
            "Require the candidate to couple source supply, dense envelope, recoverable engine, cosmic time, correction phase, and changing observability on one evolving object.",
            "EVOLVING_OBJECT_CROSS_REFERENCE",
            "little red dot source-entry and phase evolution",
            "lrd_evolution",
            ["lrd_correction_angle_manuscript"],
            ["source_supply", "dense_envelope", "engine", "cosmic_time", "correction_phase"],
            ["specific_object_test", "phase_readout", "source_entry_pressure"],
            ["rapid_source_supply", "dense_envelope", "recoverable_engine", "cosmic_time_coordinate", "correction_phase_coordinate", "spectral_visibility"],
            "USER_MANUSCRIPT_CONSTRAINT",
        ),
        resident(
            "K_compatible_exactness",
            "Heisenberg compatible-exactness pressure",
            "Reject piles that demand jointly exact values for physically incompatible observables; exactness itself must be typed by the admissible measurement context.",
            "COMPATIBLE_SIMULTANEOUS_SPECIFICATION",
            "conjugate observables and exactness demands",
            "measurement_compatibility",
            [],
            ["observable_pair", "uncertainty_bound", "measurement_context"],
            ["exactness_compatibility_gate", "conflicting_demand_locator"],
            ["conjugate_pair_declared", "uncertainty_bound_respected", "incompatible_exactness_rejected"],
            "SOURCE_PRESSURE_PLUS_PIE_NORMALIZATION",
        ),
        resident(
            "K_axiomatic_realization",
            "Hilbert axiomatic-realization pressure",
            "A formal construction must state what physical process, scale bridge, and realization would make its axioms operative rather than merely descriptive.",
            "FORMAL_TO_PHYSICAL_REALIZATION",
            "axiomatization, scale linkage, and executable realization",
            "axiomatic_construction",
            [],
            ["axiom_system", "physical_domain", "realization_map"],
            ["formalization_gate", "scale_bridge", "execution_requirement"],
            ["axioms_declared", "physical_realization_map", "cross_scale_relation"],
            "SOURCE_PRESSURE_PLUS_USER_EXTENSION",
        ),
        resident(
            "K_formal_open_boundary",
            "Goedel sufficient-recoverability pressure",
            "Do not require exhaustive internal self-certification or exact ancestral completion before construction; preserve unresolved ancestry as typed residue.",
            "SUFFICIENT_RECOVERABILITY_WITH_OPEN_ANCESTRY",
            "formal limits, ancestry, and non-total closure",
            "formal_incompleteness",
            [],
            ["formal_system_scope", "task_sufficiency", "ancestry_residue"],
            ["anti_totalization_gate", "open_ancestry_carry", "bounded_certification"],
            ["formal_scope_declared", "task_relative_sufficiency", "unresolved_ancestry_carried"],
            "SOURCE_LIMIT_PLUS_USER_OPERATIONAL_RESPONSE",
        ),
        resident(
            "K_observer_inclusion",
            "Observer-included Hilbert-space pressure",
            "Require the observer's physical inclusion and finite effective capacity when deriving meaningful readouts from a globally minimal carrier.",
            "OBSERVER_INCLUDED_EFFECTIVE_READOUT",
            "closed-universe carrier, observer capacity, and effective description",
            "observer_inclusion",
            [],
            ["fundamental_carrier", "observer_state", "effective_readout_space"],
            ["observer_binding", "capacity_bound", "effective_dimension_readout"],
            ["observer_physically_included", "observer_capacity_declared", "effective_readout_derived"],
            "CONTEMPORARY_THEORY_PRESSURE_PLUS_USER_SYNTHESIS",
        ),
        resident(
            "K_background_independence",
            "Loop-gravity geometric-stage pressure",
            "The geometry supporting construction must be generated or constrained by the account rather than smuggled in as an unexplained external stage.",
            "CONSTRUCTED_GEOMETRIC_STAGE",
            "background-independent geometry and dynamical stage",
            "quantum_geometry",
            [],
            ["geometric_state", "background_choice", "dynamics"],
            ["background_audit", "geometry_generation", "stage_dependency_test"],
            ["background_status_declared", "geometry_enters_dynamics", "external_stage_not_assumed"],
            "SOURCE_PRESSURE_PLUS_PIE_NORMALIZATION",
        ),
        resident(
            "K_definite_readout",
            "Schroedinger definite-readout pressure",
            "Separate source state, observation event, and certification; identify what produces a definite readable record and where the apparatus boundary enters.",
            "SOURCE_OBSERVATION_CERTIFICATION_SEPARATION",
            "macroscopic record, apparatus boundary, and certification",
            "measurement_readout",
            [
                "axion_hunter_terrestrial_magnetic_fields_2025",
                "axion_terrestrial_field_theory_2026",
                "axion_terrestrial_field_analysis_2026",
            ],
            ["source_state", "observation_event", "certificate"],
            ["readout_instantiation", "apparatus_boundary_audit", "three_seat_separation"],
            ["source_observation_separated", "observation_certification_separated", "definite_record_mechanism"],
            "SOURCE_THOUGHT_EXPERIMENT_PLUS_PIE_TRIAD",
        ),
        resident(
            "K_consequence_transport",
            "Cat-robin consequence-transport pressure",
            "Confining an object does not by itself confine the consequences it can transmit across the declared boundary.",
            "CONFINEMENT_DOES_NOT_BOUND_CONSEQUENCE",
            "boundary transport and downstream effects",
            "consequence_transport",
            [],
            ["confined_actor", "boundary", "transmitted_consequence"],
            ["boundary_leak_audit", "consequence_transport_test", "downstream_effect_readout"],
            ["object_boundary_declared", "consequence_channel_declared", "transport_measured"],
            "USER_CROSS_CONNECTION_FROM_LITERARY_AND_PHYSICS_THOUGHT_EXPERIMENTS",
        ),
        resident(
            "K_generator_recovery",
            "No-spoon generator-recovery pressure",
            "Recover the mechanism generating an apparent object before granting the rendered representation primitive status.",
            "GENERATED_REPRESENTATION_NOT_PRIMITIVE",
            "representation, generator, and primitive-status audit",
            "generator_recovery",
            [],
            ["rendered_object", "generator_candidate", "recovery_map"],
            ["representation_cut", "generator_search", "primitive_status_gate"],
            ["representation_identified", "generator_recovered_or_open", "primitive_status_not_assumed"],
            "CULTURAL_METAPHOR_PLUS_PIE_CONSTRUCTION_RULE",
        ),
    ]

    constituents = [
        constituent("noether_invariant_variation", "Emmy Noether — Invariant Variation Problems (1918)", "https://arxiv.org/abs/physics/0503066", "Continuous variational symmetries constrain corresponding differential relations and conservation laws.", "Preservation under variation becomes a construction constraint and transport audit.", "Whatever is built must carry governing invariants through admitted changes.", "The final sentence is the user's PIE formulation, not a quotation from Noether.", ["K_conservation"], ["E_adaptive_factory", "E_source_conservation"], "PRIMARY_SOURCE"),
        constituent("wolfram_computational_irreducibility", "Stephen Wolfram — Computational Irreducibility", "https://www.wolframscience.com/nks/p741--computational-irreducibility/", "For many systems there is no general shortcut to their evolution.", "Knowing a compact law and invariants does not erase execution or recovery accounting.", "The Rule-30 recovery experiment is the local operational descendant.", "PIE's receipt requirement is an inference and implementation, not Wolfram's formalism.", ["K_computational_accounting"], ["E_adaptive_factory", "E_self_constructor"], "PRIMARY_SOURCE_PLUS_LOCAL_DESCENDANT"),
        constituent("ashby_ultrastability", "W. Ross Ashby — Design for a Brain (1952)", "https://archive.org/download/designforbrain00ashb/designforbrain00ashb.pdf", "Ultrastability changes organization when essential variables leave viable bounds.", "Construction failure may lawfully modify the organization that generates behavior.", "The factory changes how it constructs when its products fail.", "PIE's compilation and receipt machinery remain additional structure.", ["K_adaptive_construction"], ["E_adaptive_factory", "E_geometry_constructor", "E_self_constructor"], "PRIMARY_SOURCE"),
        constituent("eddington_unification_potato", "Arthur Eddington — Fundamental Theory and the potato diagnostic", "https://archives.trin.cam.ac.uk/index.php/drafts-of-fundamental-theory-and-related-papers", "Eddington's project supplies historical pressure to derive constants within a unified physical structure.", "A unification candidate must survive assumed-number and target-leak perturbations.", "The Eddington potato asks whether constraints produced the answer or the chosen answer produced the constraints.", "The potato diagnostic belongs to the user and this PIE history, not to Eddington.", ["K_constants"], ["E_common_generator", "E_generator_representation"], "HISTORICAL_SOURCE_PLUS_USER_DIAGNOSTIC"),
        constituent("einstein_reservoir", "Albert Einstein — 1931 steady-state manuscript", "https://arxiv.org/abs/1402.0132", "Einstein explored maintaining matter density by continuous matter formation from empty space; the draft model contained a fundamental flaw.", "Any reservoir candidate must expose a conversion operator and two-sided conservation ledger.", "The reservoir is tested jointly against matter production, black-hole growth, galaxy formation, and LRD source supply.", "The joint modern targets are user/PIE pressures, not Einstein's completed mechanism.", ["K_source"], ["E_source_conservation", "E_cosmology_source"], "HISTORICAL_SOURCE_ANALYSIS"),
        constituent("lcdm_role_challenge", "Lambda-CDM — Planck 2018 cosmological constraints", "https://www.cosmos.esa.int/documents/387566/387653/Planck_2018_results_L06.pdf/38659860-210c-ffac-3921-e5eac3ae4101", "Cosmological observations constrain expansion, clustering, lensing, and inventory parameters.", "Shared-origin proposals must preserve the distinct observational obligations currently assigned to dark matter and dark energy.", "The conflation challenge asks whether the roles are separate constituents or separate responses of deeper common structure.", "The conflation challenge is the user's hypothesis to test, not a Planck conclusion.", ["K_cosmology"], ["E_cosmology_source", "E_common_generator", "E_generator_representation"], "OBSERVATIONAL_SOURCE_PLUS_USER_CHALLENGE"),
        constituent("standard_model_zoo_challenge", "Standard Model particle zoo", "https://cern.web.cern.ch/science/physics/standard-model", "The Standard Model supplies particle identities, generations, charges, masses, and interactions together with known open questions.", "Generated-mode proposals must recover those distinctions rather than rename the catalogue.", "The particle-zoo mistake challenge asks which apparent primitives are stable realizations of a smaller generator.", "The mistake diagnosis is the user's hypothesis; Standard Model data remain constraints.", ["K_particles"], ["E_particle_source", "E_common_generator", "E_generator_representation", "E_observability"], "REFERENCE_SOURCE_PLUS_USER_CHALLENGE"),
        constituent("heisenberg_uncertainty", "Werner Heisenberg — uncertainty relation", "https://doi.org/10.1007/BF01397280", "Conjugate observables are subject to limits on simultaneous specification, represented here by Delta x Delta p >= hbar/2.", "A constraint pile must test whether its exactness demands are jointly physically compatible.", "Uncertainty is assigned to Heisenberg, not Hilbert; incompatible rulers must produce located conflict rather than false closure.", "The inequality is standard modern notation; the pile interpretation is PIE's.", ["K_compatible_exactness"], ["E_exactness_axiom_boundary"], "PRIMARY_SOURCE"),
        constituent("hilbert_axiomatization", "David Hilbert — Mathematical Problems (1900)", "https://www.gutenberg.org/files/71655/71655-h/71655-h.htm", "Hilbert's sixth problem pressures the axiomatization of physics and mathematical treatment of physical theories.", "Formal axioms must declare the process and scale bridges that make them operative in a physical domain.", "Hilbert can be certain only after the observer and realization are inside the construction, not supplied as an external stage.", "The observer conclusion is the user's cross-connection through later physics, not Hilbert's statement.", ["K_axiomatic_realization", "K_observer_inclusion"], ["E_exactness_axiom_boundary", "E_geometry_constructor", "E_observer_readout"], "PRIMARY_SOURCE_PLUS_USER_CROSS_CONNECTION"),
        constituent("godel_incompleteness", "Kurt Goedel — Incompleteness Theorems (1931)", "https://richardzach.org/wp-content/uploads/2022/01/godel1931.pdf", "Sufficiently expressive effective formal systems face limits on completeness and internal consistency proof.", "Construction should require task-relative recoverability, not exhaustive internal self-certification.", "Goedel's concern is operationally eased by carrying unresolved ancestral history instead of over-defining it into counterfeit exactness.", "The operational response is the user's design rule, not a claimed resolution of Goedel's theorem.", ["K_formal_open_boundary"], ["E_exactness_axiom_boundary", "E_self_constructor"], "PRIMARY_SOURCE_PLUS_USER_OPERATIONAL_RESPONSE"),
        constituent("harlow_closed_universe_observer", "Harlow, Usatyuk, Zhao — observers in a closed universe (2025)", "https://arxiv.org/abs/2501.02359", "The paper proposes a one-dimensional real fundamental Hilbert space for a closed universe while an included observer has an approximate effective description of dimension roughly exp(S_Ob).", "Meaningful distinctions can require an observer physically included in an otherwise minimal carrier.", "Even a one-dimensional fundamental space requires the observer inside the account to recover an effective world.", "The last sentence is the user's Hilbert-space cross-connection; the dimensional claims belong to the cited paper.", ["K_observer_inclusion"], ["E_observer_readout", "E_confinement_consequence", "E_lrd_observer"], "CONTEMPORARY_PRIMARY_SOURCE_PLUS_USER_SYNTHESIS"),
        constituent("loop_quantum_gravity", "Carlo Rovelli — Loop Quantum Gravity", "https://arxiv.org/abs/gr-qc/9710008", "Loop quantum gravity is presented as a non-perturbative, background-independent quantization of general relativity with quantum-geometric spectra.", "The geometry on which a construction runs must itself enter the candidate account.", "The stage cannot remain a secret external desk holding the object in place.", "The desk formulation is PIE's analogy, not Rovelli's wording.", ["K_background_independence"], ["E_geometry_constructor"], "PRIMARY_SOURCE"),
        constituent("schrodinger_cat", "Erwin Schroedinger — cat thought experiment (1935)", "https://materias.df.uba.ar/f4Aa2012c2/files/2012/08/Schrod_cat.pdf", "The cat thought experiment pressures extension of quantum superposition and measurement language to macroscopic records.", "The pile must separate source state, observation event, apparatus boundary, and certification.", "The cat does not leave merely because the description says the box has been resolved.", "PIE's three-seat formulation is a reconstruction, not Schroedinger's notation.", ["K_definite_readout"], ["E_observer_readout", "E_confinement_consequence"], "PRIMARY_SOURCE_PLUS_PIE_RECONSTRUCTION"),
        constituent("blake_caged_robin", "William Blake — Auguries of Innocence", "https://poets.org/poem/auguries-innocence", "The poem connects a caged robin to consequences beyond the cage.", "A declared boundary on the actor does not establish a boundary on every causal consequence.", "The cat escapes its box when a robin redbreast is put in a cage: the confinement assumptions collide and the consequence channel becomes the object of audit.", "This is a user-created cross-over and logical pressure, not a scientific claim by Blake.", ["K_consequence_transport"], ["E_confinement_consequence"], "LITERARY_SOURCE_PLUS_USER_CROSS_CONNECTION"),
        constituent("matrix_no_spoon", "The Wachowskis — The Matrix (1999)", "The Matrix (film, 1999)", "The film supplies the cultural phrase 'there is no spoon.'", "A rendered object should not receive primitive status before its generator and readout relation are recovered.", "Neo understands that the apparent spoon is a generated representation, not the primitive under test.", "The formal generator-recovery interpretation belongs to the user/PIE pile.", ["K_generator_recovery"], ["E_generator_representation", "E_self_constructor"], "CULTURAL_REFERENCE_PLUS_USER_SYNTHESIS"),
        constituent(
            "axion_hunter_terrestrial_magnetic_fields_2025",
            "Taruya, Nishizawa, Himemoto — Hunting Axion Dark Matter Signatures in Low-Frequency Terrestrial Magnetic Fields (2025)",
            "https://academic.oup.com/ptep/article/2025/11/111E01/8266541",
            "The primary hunt searches 0.01–43.97 Hz terrestrial magnetic-field data and retains 342 candidates; its highest-SNR candidate is 15.6250 Hz at SNR 13.342.",
            "The 15.6250 Hz face is admitted as an empirical readout candidate whose source and relation to the sweep construction remain open.",
            "This is the predator/main source; its two 2026 papers are descendants that elaborate the signal model and audit the candidate selection.",
            "Candidate status is not an axion detection, a background veto, or evidence that PIE generated the frequency.",
            ["K_cosmology", "K_definite_readout"],
            ["E_observer_readout", "E_observability"],
            "PRIMARY_EMPIRICAL_PREDATOR",
        ),
        constituent(
            "axion_terrestrial_field_theory_2026",
            "Taruya, Nishizawa, Himemoto — Signature of Axion Dark Matter in Low-Frequency Terrestrial Electromagnetic Fields: Formulation and Predictions (2026)",
            "https://academic.oup.com/ptep/article/2026/7/073B06/8691578",
            "The theory companion derives the conditional terrestrial electromagnetic signal, including conductivity, Earth-ionosphere cavity response, Schumann structure, and geographic dependence.",
            "It supplies the forward-model face required to compare a generated readout with the hunter's search channel.",
            "It is a theory descendant of the hunter source family, not the empirical authority for the 15.6250 Hz candidate.",
            "The forward model predicts what an axion-induced signal could look like; it neither detects axions nor derives the PIE operator.",
            ["K_cosmology", "K_definite_readout"],
            ["E_observer_readout", "E_observability"],
            "THEORY_DESCENDANT_OF_EMPIRICAL_HUNT",
        ),
        constituent(
            "axion_terrestrial_field_analysis_2026",
            "Nishizawa, Taruya, Himemoto — Axion Dark Matter Search from Terrestrial Magnetic Fields at Extremely Low Frequencies (2026)",
            "https://academic.oup.com/ptep/article/2026/7/073E02/8704104",
            "The analysis companion documents the full search and filters, retaining 65 SNR>3 candidates after persistence and neat-frequency cuts; 15.6250 Hz remains the highest-SNR entry at 13.342.",
            "It supplies the audit face for candidate selection and exposes the unresolved background/veto boundary.",
            "It is the data-analysis descendant of the hunter, not a separate discovery claim.",
            "Retention after stated cuts does not establish an axion origin; independent veto and cross-station evidence remain owed.",
            ["K_cosmology", "K_definite_readout"],
            ["E_observer_readout", "E_observability"],
            "ANALYSIS_DESCENDANT_OF_EMPIRICAL_HUNT",
        ),
        constituent("kokorev_lrd_cocoon", "Kokorev et al. — dense gas cocoon around an LRD (2025)", "https://arxiv.org/abs/2511.07515", "The work reports a dense, partly ionized cocoon supported by multiple spectral diagnostics including Fe II lines, scattering wings, and fluorescence.", "The LRD candidate must satisfy these concrete spectral constraints jointly rather than one at a time.", "The observations constrain the correction-angle and reservoir construction without themselves proving it.", "The user's mechanism remains a candidate tested by the observations.", ["K_LRD"], ["E_observability", "E_lrd_observer"], "CONTEMPORARY_OBSERVATIONAL_SOURCE"),
        constituent("lrd_correction_angle_manuscript", "Ricards Racs — LRD correction-angle evolution manuscript", str((WORKSPACE / "LRD_correction_angle_evolution_summary.md").resolve()), "The manuscript develops engine, cocoon, host, source-entry residue, correction-angle evolution, cosmic time, and redshift relations.", "LRD phase and time become a specific evolving-object cross-reference for candidate G.", "The reservoir-to-matter connection remains explicitly unfinished and must not be filled by label matching.", "This is the user's research manuscript and stated open boundary.", ["K_LRD", "K_source", "K_observer_inclusion"], ["E_source_conservation", "E_observability", "E_lrd_observer"], "USER_MANUSCRIPT"),
        constituent("pie_ratio_construendi", "PIE — Ratio Construendi constraint-pile grammar", str(grammar.resolve()), "The grammar records typed intake, attachment, intersection, residue, perturbation, recovery, compilation, execution, and binding.", "The explanatory reconstruction now acts as the normative intake/compiler contract for V2.", "The object was reconstructed from how the user built PIE, not imported from one prior author.", "This constituent is PIE architecture and method provenance.", ["K_adaptive_construction", "K_formal_open_boundary", "K_generator_recovery"], ["E_adaptive_factory", "E_self_constructor", "E_generator_representation"], "PIE_ARCHITECTURE"),
        constituent("pie_rule30_recovery", "PIE — Rule-30 recovery experiment and receipts", str((WORKSPACE / "rule30/RULE30_ALL_T_RECOVERABILITY_PROOF.md").resolve()), "The local experiment distinguishes retained-face recovery from the work needed to generate the trajectory.", "Exact recovery can coexist with computationally expensive generation.", "Preserve both information and computation ledgers.", "This is local PIE evidence, not a general proof about every computational system.", ["K_computational_accounting", "K_conservation"], ["E_adaptive_factory", "E_self_constructor"], "LOCAL_RESEARCH_ARTIFACT"),
        constituent(
            "invariant_ceiling_ouroboros",
            "PIE/User synthesis - invariant ceiling and Ouroboros",
            str(invariant_ceiling_packet.resolve()),
            "The packet proposes a recursively applied certification boundary: the criterion used to reject self-promotion must itself remain auditable.",
            "A closed carrier can manufacture an internal comparator by partition, provided the comparator is not identified with the active state it certifies; its own audit must be temporally unrolled into the next immutable generation.",
            "The construction grammar and the invariant-ceiling demand are treated as two recursion levels of one self-auditing relation.",
            "The packet is a user/LLM synthesis. It is not attributed to Noether, Goedel, Harlow, theology, or Latin, and its metaphysical reading does not compile.",
            ["K_formal_open_boundary", "K_observer_inclusion", "K_definite_readout", "K_generator_recovery", "K_adaptive_construction"],
            ["E_self_constructor", "E_observer_readout", "E_generator_representation", "E_invariant_ceiling_self_audit"],
            "USER_SYNTHESIS_PACKET",
        ),
        constituent(
            "action_seat_inverse_variational",
            "PIE/User synthesis - action seat inverse-variational test",
            str(action_seat_packet.resolve()),
            "The packet distinguishes a linguistic vacancy, a candidate action seat, and the action functional S_G, then proposes recovering the latter from already-forced dynamics.",
            "The unified-field-equation demand seats a constrained first-order variational action on an extended state with auxiliary multipliers; only a multiplier-free native physical reduction remains open, while provenance and residue remain audit coordinates unless independently made dynamical.",
            "The missing letter S may be compared with the independently recovered action seat only after construction; it contributes no derivational force.",
            "The packet proposes a test. It does not supply a Lagrangian, prove variational integrability, or establish that every forced flow has an action.",
            ["K_conservation", "K_axiomatic_realization", "K_background_independence", "K_compatible_exactness", "K_generator_recovery"],
            ["E_adaptive_factory", "E_exactness_axiom_boundary", "E_geometry_constructor", "E_common_generator", "E_variational_unification"],
            "USER_SYNTHESIS_PACKET",
        ),
        constituent("user_factory_bear_bar", "User factory, bear, and bar constructions", "THIS_CONVERSATION_PROVENANCE", "These are user-authored construction metaphors and tests.", "Factory maps to self-changing construction; bear maps source versus observation versus certification; bar maps joint constraint pressure producing a survivor.", "Build the factory that discovers and builds; source is not observation or certification; the survivor emerges from interacting demands.", "These metaphors are user synthesis and must compile only through their typed resident mappings.", ["K_adaptive_construction", "K_definite_readout", "K_consequence_transport", "K_generator_recovery"], ["E_observer_readout", "E_self_constructor", "E_generator_representation"], "USER_SYNTHESIS"),
    ]

    hyperedges = [
        {
            "id": "E_adaptive_factory",
            "members": ["K_conservation", "K_computational_accounting", "K_adaptive_construction"],
            "relation": "CONSTRUCTION_MACHINERY",
            "joint_obligations": ["preserve essential invariants while changing organization", "execute and receipt the search trajectory"],
        },
        {
            "id": "E_source_conservation",
            "members": ["K_conservation", "K_source", "K_LRD"],
            "relation": "SOURCE_ENTRY_BALANCE",
            "joint_obligations": ["nabla_mu T_matter^(mu nu)=Q^nu", "nabla_mu T_reservoir^(mu nu)=-Q^nu", "connect Q^nu to LRD source supply"],
        },
        {
            "id": "E_cosmology_source",
            "members": ["K_source", "K_cosmology"],
            "relation": "RESERVOIR_COSMOLOGY_COUPLING",
            "joint_obligations": ["propagate source mechanism into clustering, lensing, and expansion", "preserve role distinctions"],
        },
        {
            "id": "E_particle_source",
            "members": ["K_source", "K_particles", "K_LRD"],
            "relation": "MATTER_PRODUCT_COUPLING",
            "joint_obligations": ["Q^nu determines produced matter class", "produced matter supports the LRD envelope and engine"],
        },
        {
            "id": "E_common_generator",
            "members": ["K_constants", "K_cosmology", "K_particles"],
            "relation": "COMMON_GENERATOR_COLLISION",
            "joint_obligations": ["one candidate generator emits distinct constant, cosmology, and particle readouts", "input ablation preserves only forced relations"],
        },
        {
            "id": "E_observability",
            "members": ["K_cosmology", "K_particles", "K_LRD"],
            "relation": "PHASE_TO_OBSERVABLE",
            "joint_obligations": ["separate cosmic time from correction phase", "derive changing spectral visibility from physical organization"],
        },
        {
            "id": "E_exactness_axiom_boundary",
            "members": ["K_compatible_exactness", "K_axiomatic_realization", "K_formal_open_boundary"],
            "relation": "COMPATIBLE_SUFFICIENT_FORMALIZATION",
            "joint_obligations": ["reject incompatible exactness demands", "compile enough structure for the physical task", "carry what cannot be internally totalized"],
        },
        {
            "id": "E_observer_readout",
            "members": ["K_observer_inclusion", "K_definite_readout", "K_axiomatic_realization"],
            "relation": "OBSERVER_BOUND_REALIZATION",
            "joint_obligations": ["include the observer in the modeled carrier", "separate source, observation, and certification", "bind the effective readout to a physical realization"],
        },
        {
            "id": "E_geometry_constructor",
            "members": ["K_background_independence", "K_adaptive_construction", "K_axiomatic_realization"],
            "relation": "CONSTRUCTED_STAGE_AND_CONSTRUCTOR",
            "joint_obligations": ["do not assume an unexplained external geometry", "permit organization refinement", "show how the formal object becomes operative"],
        },
        {
            "id": "E_confinement_consequence",
            "members": ["K_definite_readout", "K_consequence_transport", "K_observer_inclusion"],
            "relation": "BOUNDARY_READOUT_TRANSPORT",
            "joint_obligations": ["distinguish confinement of an actor from confinement of its effects", "locate the observation boundary", "measure what consequence crosses"],
        },
        {
            "id": "E_generator_representation",
            "members": ["K_generator_recovery", "K_constants", "K_cosmology", "K_particles"],
            "relation": "APPARENT_OBJECT_TO_COMMON_GENERATOR",
            "joint_obligations": ["withhold primitive status from rendered objects", "recover one generator only where distinct readout obligations survive", "ablate target-fed structure"],
        },
        {
            "id": "E_self_constructor",
            "members": ["K_formal_open_boundary", "K_adaptive_construction", "K_generator_recovery", "K_computational_accounting"],
            "relation": "CONSTRUCTOR_UNDER_ITS_OWN_CONSTRAINTS",
            "joint_obligations": ["apply construction pressure to the constructor", "retain trajectory and ancestry residue", "refine organization without demanding total self-proof"],
        },
        {
            "id": "E_invariant_ceiling_self_audit",
            "members": ["K_formal_open_boundary", "K_observer_inclusion", "K_definite_readout", "K_generator_recovery", "K_adaptive_construction"],
            "relation": "PARTITIONED_COMPARATOR_UNDER_ITS_OWN_AUDIT",
            "joint_obligations": [
                "partition the calibration criterion from the active object being certified",
                "submit the criterion to the same provenance, perturbation, and residue discipline",
                "unroll self-audit across immutable generations so each generation remains acyclic",
                "do not promote an internally manufactured comparator into a metaphysical exterior",
            ],
        },
        {
            "id": "E_variational_unification",
            "members": ["K_conservation", "K_axiomatic_realization", "K_background_independence", "K_observer_inclusion", "K_source", "K_compatible_exactness", "K_generator_recovery"],
            "relation": "INVERSE_VARIATIONAL_UNIFICATION",
            "joint_obligations": [
                "seek one action functional over the declared physical coordinates",
                "recover the forced projector flow and source exchange as Euler-Lagrange consequences or carry failure",
                "seat the constrained multiplier action, and require Helmholtz conditions only before promoting a multiplier-free original-coordinate reduction",
                "exclude provenance and residue from variation unless independently made dynamical",
                "withhold all evidential force from the linguistic missing-S event",
            ],
        },
        {
            "id": "E_lrd_observer",
            "members": ["K_LRD", "K_observer_inclusion", "K_definite_readout", "K_consequence_transport"],
            "relation": "EVOLVING_OBJECT_TO_OBSERVER_READOUT",
            "joint_obligations": ["separate cosmic time, correction phase, and observation aperture", "derive spectral visibility from the evolving object", "carry unobserved consequences rather than deleting them"],
        },
    ]

    pile = {
        "schema": "pie_v2_constraint_pile_spec_v0_1",
        "pile_id": PILE_ID,
        "label": "Epoch 5 Theory-Zoo Generative Structure Constraint Pile",
        "historical_parent_epoch": "EPOCH 5",
        "historical_parent_work": "theory_zoo",
        "parent_sources": ["epoch5_theory_zoo_v04", "epoch5_lcdm_sm_hessian", "epoch5_eddington_bridge", "epoch5_historical_thread"],
        "imported_descendants": ["epoch6_conservation_doodles", "rule30_recoverability", "rule30_noether_edge", "ashby_design_for_a_brain", "einstein_steady_state_draft_analysis", "lrd_correction_angle_manuscript", "invariant_ceiling_synthesis_packet", "action_seat_inverse_variational_packet", "axion_hunter_terrestrial_magnetic_fields_2025", "axion_terrestrial_field_theory_2026", "axion_terrestrial_field_analysis_2026"],
        "unknown": "What can be constructed, remain distinguishable, and be recovered when all admitted constraints act together, including on the constructor?",
        "candidate_question": "What generative structure G can produce the constants, source-entry, cosmological, particle, LRD, observer, geometry, and readout faces under one auditable action criterion while preserving every admitted constraint and carrying unresolved residue?",
        "construction_triad": {
            "actor": "candidate G with dynamics, readout maps, construction procedure, and residue",
            "actionable_surface": "the typed cross-domain constraint hypergraph",
            "action": "RatioConstruendi intersection, compilation, execution, binding, perturbation, and carry",
        },
        "candidate_contract": {
            "symbol": "G",
            "required_parts": ["dynamics", "readout_maps", "construction_procedure", "residue"],
            "required_cross_domain_consequence": "the same candidate determines Q^nu, the produced matter class, later organization, and observable readouts",
            "closure_requires": ["evaluated constraint fiber", "bound witness", "matched perturbations", "explicit residue"],
        },
        "intersection": "K = K_conservation cap K_computational_accounting cap K_adaptive_construction cap K_constants cap K_source cap K_cosmology cap K_particles cap K_LRD cap K_compatible_exactness cap K_axiomatic_realization cap K_formal_open_boundary cap K_observer_inclusion cap K_background_independence cap K_definite_readout cap K_consequence_transport cap K_generator_recovery",
        "coupled_target": "candidate -> cross-domain consequences -> joint comparison -> located residue -> refined construction",
        "source_ledger": {
            "matter": "nabla_mu T_matter^(mu nu)=Q^nu",
            "reservoir": "nabla_mu T_reservoir^(mu nu)=-Q^nu",
            "coupling_rule": "the same candidate must determine Q^nu, what matter is produced, and how later organization becomes observable",
        },
        "constituents": constituents,
        "residents": residents,
        "hyperedges": hyperedges,
        "execution_order": EXECUTION_ORDER,
        "candidates": [],
        "initial_residue": [
            "candidate G architecture is structurally forced; its physical realization remains open",
            "the partitioned invariant ceiling has no unique physical calibration witness",
            "S_G has a constrained variational realization; a unique multiplier-free physical reduction remains open",
            "the linguistic missing-S event carries zero derivational force",
            "reservoir-to-matter conversion current Q remains open",
            "shared generator parent is bound; domain readout equations and witnesses remain open",
            "LRD phase correlation does not itself construct source entry",
            "cross-domain witness and matched perturbation packet remain owed",
            "compatible exactness has not yet been evaluated against candidate G",
            "observer, apparatus, and certification have not yet been bound into one executed readout",
            "background-independent geometry has not yet been coupled to the candidate dynamics",
            "cat-robin consequence transport is a typed user cross-connection, not a witnessed physical law",
            "the 15.6250 Hz terrestrial-field candidate is empirically retained but its physical source and relation to the sweep construction remain unresolved",
            "task-relative formal sufficiency has not yet survived candidate perturbation",
        ],
        "terminal_policy": {
            "current": "STRUCTURAL_G_CONSTRUCTED_REALIZATION_OPEN",
            "forbidden": ["PASS", "UNIFICATION_CLOSED", "PHYSICAL_THEORY_IDENTIFIED"],
            "reason": "the pile forces one generator architecture, while its Lagrangian, field solutions, domain readouts, and physical witnesses remain open",
        },
    }

    registry = {
        "schema": "pie_v2_constraint_pile_registry_v0_1",
        "normative_contract": "architecture/ratio_construendi_workspace_contract_v0_1.json",
        "piles": [
            {
                "pile_id": PILE_ID,
                "status": "ACTIVE_CONSTRUCTION_SURFACE",
                "historical_parent_epoch": "EPOCH 5",
                "historical_parent_work": "theory_zoo",
                "spec_path": f"piles/{PILE_ID}/PILE_SPEC_v0_1.json",
                "read_path": f"piles/{PILE_ID}/PILE_READ_v0_1.md",
                "receipt_path": "runs/constraint_pile_factory_v0_1/EPOCH_5_THEORY_ZOO_GENERATIVE_STRUCTURE_LATEST_v0_1.json",
            },
            {
                "pile_id": "sweep_transport_operator_v0_1",
                "status": "ACTIVE_CONSTRUCTION_SURFACE",
                "historical_parent_epoch": "EPOCH 13",
                "historical_parent_work": "self_projection_and_conjugate_operational_lanes",
                "spec_path": "piles/sweep_transport_operator_v0_1/PILE_SPEC_v0_1.json",
                "read_path": "piles/sweep_transport_operator_v0_1/PILE_READ_v0_1.md",
                "receipt_path": "runs/constraint_pile_factory_v0_1/SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json",
            },
            {
                "pile_id": "em_gravity_scaling_coupling_v0_1",
                "status": "ACTIVE_RECONSTRUCTED_EXPERIMENT",
                "historical_parent_epoch": "EPOCH 5",
                "historical_parent_work": "theory_zoo_response_hessian_with_epoch_13_sweep_descendant",
                "spec_path": "piles/em_gravity_scaling_coupling_v0_1/PILE_SPEC_v0_1.json",
                "read_path": "piles/em_gravity_scaling_coupling_v0_1/PILE_READ_v0_1.md",
                "receipt_path": "runs/constraint_pile_factory_v0_1/EM_GRAVITY_SCALING_COUPLING_LATEST_v0_1.json",
            },
        ],
    }

    constituent_ledger = {
        "schema": "pie_v2_constraint_pile_constituent_ledger_v0_1",
        "pile_id": PILE_ID,
        "historical_parent_epoch": "EPOCH 5",
        "historical_parent_work": "theory_zoo",
        "joint_question": pile["unknown"],
        "layer_rule": "constituent != resident != hyperedge != candidate",
        "constituents": constituents,
    }
    constituent_lines = [
        "# Epoch 5 Theory-Zoo Constraint-Pile Constituent Ledger",
        "",
        f"- pile: `{PILE_ID}`",
        "- status: `RECORDED_AT_INTAKE_NOT_COMPILED_AS_AUTHOR_CLAIMS`",
        "- rule: `constituent != resident constraint != hyperedge != candidate`",
        "",
        "## Joint Question",
        "",
        pile["unknown"],
        "",
        "## Constituents",
        "",
        "| id | work / author | reference | source contribution | PIE inference | user cross-connection | resident attachments |",
        "|---|---|---|---|---|---|---|",
    ]
    for item in constituents:
        values = [
            item["id"],
            item["label"],
            f"[source]({item['reference']})" if item["reference"].startswith(("http://", "https://")) else f"`{item['reference']}`",
            item["source_contribution"],
            item["pie_inference"],
            item["user_cross_connection"],
            ", ".join(item["maps_to_residents"]),
        ]
        constituent_lines.append("| " + " | ".join(value.replace("|", "\\|").replace("\n", " ") for value in values) + " |")
    constituent_lines.extend(
        [
            "",
            "## Attribution Boundary",
            "",
            "A source contribution, PIE inference, and user cross-connection remain three distinct provenance coordinates. Recording all three in one row does not attribute the latter two to the cited author.",
            "",
            "## Compiler Boundary",
            "",
            "Only normalized resident constraints and typed hyperedges enter the compiler. Constituents remain the intake ancestry from which those executable pressures were recovered.",
        ]
    )

    dump("architecture/ratio_construendi_workspace_contract_v0_1.json", contract)
    dump("provenance/constraint_pile_source_snapshot_v0_1.json", snapshot)
    dump("piles/registry/constraint_pile_registry_v0_1.json", registry)
    dump(f"piles/{PILE_ID}/PILE_SPEC_v0_1.json", pile)
    dump(f"piles/{PILE_ID}/CONSTITUENT_LEDGER_v0_1.json", constituent_ledger)
    write(f"piles/{PILE_ID}/CONSTITUENT_LEDGER_v0_1.md", "\n".join(constituent_lines))
    write(
        "architecture/RATIO_CONSTRUENDI_LOGICAL_NECESSITY_RECONSTRUCTION_NOTE_v0_1.md",
        r"""# Ratio Construendi: Reconstruction of the Logical Necessity of the Pile

**Status:** `USER_METHOD_RECONSTRUCTED_AS_NORMATIVE_V2_INTAKE_AND_COMPILER_DEMAND`

## What Was Reconstructed

The pile was not adopted as a decorative metaphor and was not imported whole
from any cited author. It was recovered from the repeated method by which the
user built PIE:

1. encounter an unknown that cannot be named safely;
2. add independently motivated constraints rather than guessing the object;
3. record what each constraint can attach to;
4. force the constraints to act jointly;
5. preserve the survivor fiber and every unresolved alternative;
6. perturb inputs, relations, apertures, and construction paths;
7. remove residents whose absence changes nothing;
8. compile and execute the minimal surviving construction;
9. bind the produced witness into later state;
10. use carried residue as pressure for the next construction.

The method therefore had to become explicit only after PIE itself existed. PIE
already embodied many of these operations; it did not yet possess a provenance-
preserving account of how those operations had been forced into existence.

## Why the Pile Is Logically Forced

A bare list cannot record which constraints interact. A set of pairwise links
cannot represent genuinely multiway obligations. A graph without provenance
cannot distinguish a source result from a PIE inference or user synthesis. A
constraint without ablation cannot show that it contributes discriminatory
force. A description without compile, execute, and bind cannot instantiate its
survivor. A self-improvement loop without residue cannot generate its next
construction pressure.

Consequently the least sufficient object has four non-collapsible levels:

```text
source constituent -> normalized resident constraint -> typed hyperedge -> candidate under test
```

and two operational faces:

```text
INTAKE: preserve ancestry, attribution, scope, aptitudo, and proposed attachments
COMPILER: intersect residents, execute candidates, perturb, measure valere, and carry residue
```

## Attribution Discipline

Noether, Wolfram, Ashby, Eddington, Einstein, Heisenberg, Hilbert, Goedel,
Rovelli, Schroedinger, Blake, Harlow/Usatyuk/Zhao, the LRD observers, and the
other sources in the constituent ledger do not become retroactive authors of
PIE. Their work supplies distinct pressures. PIE supplies the normalization and
compiler. The user supplies the cross-connections that made the joint pile
visible.

In particular:

- uncertainty is Heisenberg's pressure; Hilbert supplies axiomatic-construction
  pressure;
- Goedel's limit is not claimed to be solved: PIE responds operationally by
  requiring task-relative sufficiency and carrying unresolved ancestry;
- the one-dimensional closed-universe Hilbert-space proposal belongs to
  Harlow, Usatyuk, and Zhao; the observer-inclusion reading is its PIE/user
  cross-connection;
- the cat-robin escape is a typed boundary-transport thought experiment, not a
  scientific claim attributed to Schroedinger or Blake;
- `there is no spoon` is a generator-recovery pressure, not a physics result.

## Resulting Demand on PIE v2

Every active V2 inquiry is now required to preserve its constituent ledger,
normalize those constituents into typed resident constraints, state all
cross-connections as hyperedges, and compile only candidates that satisfy the
same joint surface. Overdefinition is permitted at intake. Minimality is earned
later by ablation:

\[
\mathfrak P^\star
=
\operatorname*{arg\,min}_{\mathfrak P'\subseteq\mathfrak P}
\left\{
|\mathfrak P'| : K(\mathfrak P')=K(\mathfrak P)
\right\}.
\]

The current theory-zoo pile forces and constructs one minimal generator
architecture G_star=(Z,S_G,Pi,Q,R,U,M,Xi,rho). This is a structural
construction, not a fabricated numerical theory. Its constrained variational
action is seated; a unique multiplier-free native physical action, field
solutions, source-conversion dynamics, domain readouts, and matched physical
witnesses remain explicit open realization coordinates.
""",
    )
    write(
        "piles/README.md",
        """# PIE v2 Constraint Piles

Active V2 inquiries are organized as typed constraint piles under the normative
Ratio Construendi grammar. Historical Epoch files remain immutable provenance.

Each pile has two non-collapsible faces. Intake records source constituents,
PIE inferences, user cross-connections, attribution boundaries, and proposed
attachments. Compilation consumes only normalized residents and typed
hyperedges, then evaluates candidate fibers, perturbations, valere, and residue.
The factory emits append-only generation receipts plus a latest pointer.
The current pile constructs a structurally forced generator architecture and
keeps every unwitnessed physical coordinate open. Structural survival never
promotes an unspecified action, field solution, spectrum, or constant to fact.

Workspace roles are separated: architecture owns grammar, core owns compiled
forms, geometry/constants/theorems supply residents, hypotheses stage candidates,
piles own active inquiry composition, provenance owns ancestry, runs own history,
and runtime consumes compiled forms without authorizing construction.
""",
    )

    constructor = V2 / "tools" / "construct_forced_generator_g_v0_1.py"
    subprocess.run([sys.executable, str(constructor)], cwd=V2, check=True)
    generator_receipt_path = V2 / "runs" / "forced_generator_g_v0_1" / "FORCED_GENERATOR_G_LATEST_v0_1.json"
    generator_receipt = json.loads(generator_receipt_path.read_text(encoding="utf-8-sig"))

    factory = V2 / "tools" / "run_constraint_pile_factory_v0_1.py"
    subprocess.run([sys.executable, str(factory)], cwd=V2, check=True)
    latest = V2 / registry["piles"][0]["receipt_path"]
    latest_receipt = json.loads(latest.read_text(encoding="utf-8-sig"))
    build_receipt = {
        "schema": "pie_v2_constraint_pile_workspace_build_receipt_v0_1",
        "generated_at": now,
        "status": "NORMATIVE_CONSTRAINT_PILE_BOUND",
        "pile_count": len(registry["piles"]),
        "historical_parent_epoch": "EPOCH 5",
        "historical_parent_work": "theory_zoo",
        "source_count": len(sources),
        "constituent_count": len(constituents),
        "resident_count": len(residents),
        "hyperedge_count": len(hyperedges),
        "source_hashes_valid": not missing,
        "forced_generator_status": generator_receipt["status"],
        "forced_generator_candidate": generator_receipt["candidate_id"],
        "forced_generator_open_realization_count": len(generator_receipt["open_realization_coordinates"]),
        "factory_closure": latest_receipt["closure"],
        "candidate_fiber": latest_receipt["candidate_fiber"]["state"],
    }
    dump("runs/constraint_pile_workspace_v0_1/BUILD_RECEIPT_v0_1.json", build_receipt)
    print(json.dumps(build_receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
