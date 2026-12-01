from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PILE_ID = "em_gravity_scaling_coupling_v0_1"
PILE_DIR = ROOT / "piles" / PILE_ID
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


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            value.update(block)
    return value.hexdigest()


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


def resident(
    resident_id: str,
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
        "id": resident_id,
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
    excerpt_path = ROOT / "provenance" / "intake" / "EM_GRAVITY_COUPLING_CLAUDE_CHAT_EXCERPT_v0_1.md"
    prior_derivation = PILE_DIR / "PILE_DERIVATION_v0_1.md"
    candidate_registry = ROOT / "natural_constants" / "registry" / "candidate_relation_registry_v0_1.json"
    sweep_binding = ROOT / "core" / "sweep_transport_operator_binding_v0_1.json"
    sweep_lcdm = ROOT / "runs" / "sweep_lcdm_readout_v0_1" / "SWEEP_LCDM_READOUT_LATEST_v0_1.json"
    theory_zoo_spec = ROOT / "piles" / "epoch_5_theory_zoo_generative_structure_v0_1" / "PILE_SPEC_v0_1.json"
    hessian_summary = ROOT.parent / "runs" / "epoch_5_lambdacdm_sm_response_hessian_v0_2" / "epoch_5_lambdacdm_sm_response_hessian_v0_2.json"
    hessian_matrix = ROOT.parent / "runs" / "epoch_5_lambdacdm_sm_response_hessian_v0_2" / "lambdacdm_standard_model_response_hessian_v0_2.json"

    required = [
        excerpt_path,
        prior_derivation,
        candidate_registry,
        sweep_binding,
        sweep_lcdm,
        theory_zoo_spec,
        hessian_summary,
        hessian_matrix,
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise RuntimeError(f"Missing EM-gravity pile ancestry: {missing}")

    constituents = [
        constituent(
            "user_claude_experiment_receipt",
            "User-supplied Claude chat excerpt",
            str(excerpt_path.resolve()),
            "Preserves the actual sequence: blind sweep/LambdaCDM/hunter experiment, result, user introduction of QCD during interpretation, first shallow construction, user pressure for physics, further QCD lock-in, and the author's note.",
            "The experiment is recoverable only if the chronology remains distinct from the cleaned result.",
            "The underlying experiment was blind to QCD. The user introduced QCD from intuition only after its result existed; the further role-preserving physical lock-in belongs to interpretation.",
            "The transcript witnesses what was said and in which order. It does not independently certify the physics stated by either participant.",
            ["K_experiment_chronology", "K_qcd_dual_bridge", "K_claim_boundary"],
            ["E_construction_event", "E_qcd_two_ended_bridge"],
            "USER_SUPPLIED_EXPERIMENT_RECEIPT",
        ),
        constituent(
            "sweep_lcdm_readout",
            "PIE sweep / LambdaCDM readout receipt",
            str(sweep_lcdm.resolve()),
            "Records a non-unique dynamics-preserving readout from the sweep advance subgroup to an Einstein-de Sitter dust chart with field residual near machine precision.",
            "Supplies the gravity/void readout face entering the later coupling pile; it does not make LambdaCDM the unique PIE dynamics.",
            "The LambdaCDM face belongs to the blind experiment result that precedes the QCD interpretation.",
            "The receipt witnesses the prior readout only. It does not contain the later QCD coupling result.",
            ["K_gravity_face", "K_claim_boundary"],
            ["E_force_ratio_bridge", "E_construction_event"],
            "PIE_RUNTIME_RECEIPT",
        ),
        constituent(
            "epoch5_response_hessian_v02",
            "Epoch 5 LambdaCDM / Standard Model response Hessian v0.2",
            str(hessian_matrix.resolve()),
            "Records the source/readout coupled 2x2 block, invariant carry-residue seat, non-equivalent response Hessians, and maximum quotient-label-control discord.",
            "Rejects the earlier clean assignment of void advance and planet reflection to independent generators; the readout is coupled to the matter/radiation bridge.",
            "The Hessian is used to recover how the earlier surface was changed before QCD entered the pile.",
            "The matrix is prior PIE evidence about response structure, not a derivation of QCD or of the force-ratio equation.",
            ["K_hessian_surface", "K_definite_readout"],
            ["E_definite_readout_hessian", "E_construction_event"],
            "PIE_HESSIAN_RECEIPT",
        ),
        constituent(
            "theory_zoo_resident_definitions",
            "Theory-zoo resident definitions",
            str(theory_zoo_spec.resolve()),
            "Defines K_cosmology as distinct cosmological roles and K_definite_readout as source/observation/certification separation.",
            "Prevents labels from substituting for the actual resident pressures during reconstruction.",
            "K_definite_readout names a result-producing three-seat relation, not the axion cavity mechanism itself.",
            "These definitions constrain the pile grammar; they do not supply the QCD connection.",
            ["K_definite_readout", "K_claim_boundary"],
            ["E_definite_readout_hessian", "E_construction_event"],
            "PIE_CONSTRAINT_DEFINITION",
        ),
        constituent(
            "axion_hunter_2025",
            "Taruya–Nishizawa–Himemoto axion hunter (2025)",
            "https://doi.org/10.1093/ptep/ptaf136",
            "Supplies the terrestrial magnetic-field search and retained 15.6250 Hz, SNR 13.342 candidate.",
            "The candidate is a definite record with source, observation, and certification coordinates; its physical origin remains unresolved.",
            "The hunter supplies the electromagnetic readout face of the blind experiment result.",
            "The paper does not claim the PIE coupling law and does not establish that the retained line is an axion.",
            ["K_em_readout", "K_definite_readout", "K_claim_boundary"],
            ["E_qcd_two_ended_bridge", "E_definite_readout_hessian"],
            "PRIMARY_EMPIRICAL_PREDATOR",
        ),
        constituent(
            "axion_terrestrial_theory_2026",
            "Terrestrial-field axion theory descendant (2026)",
            "https://doi.org/10.1093/ptep/ptag097",
            "Supplies the conditional axion-to-terrestrial-field forward model, Earth–ionosphere boundary problem, Schumann structure, and geographic dependence.",
            "Provides a physical observation map while remaining separate from certification of the 15.6250 Hz record.",
            "Its axion sector becomes one side of the conditional QCD axion bridge only after QCD is introduced during post-result interpretation.",
            "The paper does not make the QCD-axion assumption for the retained candidate and does not derive the EM/gravity scaling synthesis.",
            ["K_em_readout", "K_definite_readout", "K_qcd_dual_bridge"],
            ["E_qcd_two_ended_bridge", "E_definite_readout_hessian"],
            "THEORY_DESCENDANT_OF_EMPIRICAL_HUNT",
        ),
        constituent(
            "axion_terrestrial_analysis_2026",
            "Terrestrial-field axion search analysis descendant (2026)",
            "https://doi.org/10.1093/ptep/ptag108",
            "Supplies the expanded search, persistence and neat-frequency filters, and retained candidate table.",
            "Sharpens the certificate seat without converting the retained line into an axion detection.",
            "The analysis preserves the electromagnetic result surface used by the pile.",
            "Candidate retention is not source identification.",
            ["K_em_readout", "K_definite_readout", "K_claim_boundary"],
            ["E_qcd_two_ended_bridge", "E_definite_readout_hessian"],
            "ANALYSIS_DESCENDANT_OF_EMPIRICAL_HUNT",
        ),
        constituent(
            "grav_em_residual_law_prior",
            "Prior grav_em_residual_law and sweep carrier",
            str(candidate_registry.resolve()),
            "Preserves the prior unseated candidate log10 force-ratio equation and its owed readout morphism, independent witness, and matched perturbations.",
            "Its 11/60/1/60 numerical face is attached to the experiment but is not allowed to author the standard QCD bridge or grade itself.",
            "The user supplied the demand for a scaling law coupling EM and gravity rather than a standalone solution for G.",
            "The registry is prior PIE ancestry. Its numerical agreement is recorded, not promoted into the physical basis of the QCD lock-in.",
            ["K_scaling_not_standalone_G", "K_claim_boundary"],
            ["E_force_ratio_bridge", "E_construction_event"],
            "PIE_CARRIED_CANDIDATE",
        ),
        constituent(
            "sweep_carrier_binding",
            "Seated sweep carrier binding",
            str(sweep_binding.resolve()),
            "Supplies the dihedral carrier, complement separator, shared INT=60 interface, and exact runtime receipt hashes.",
            "Locates the prior 11/60/1/60 face without making it the source of established QCD physics.",
            "The carrier is the PIE construction surface on which the earlier residual law was seated.",
            "Carrier ancestry and physical interpretation remain distinct coordinates.",
            ["K_scaling_not_standalone_G", "K_claim_boundary"],
            ["E_force_ratio_bridge", "E_construction_event"],
            "PIE_CORE_BINDING",
        ),
        constituent(
            "qcd_user_intuition_and_llm_mapping",
            "User-introduced QCD / LLM physics mapping",
            str(excerpt_path.resolve()),
            "Records the post-result QCD intake followed by the LLM-supplied force-ratio factorization, dimensional-transmutation relation, and conditional QCD-axion relation.",
            "QCD can occupy both ends of the supplied problem: proton mass on the force-ratio side and the conditional axion mass/decay-constant relation on the readout side.",
            "The user introduced QCD by intuition after the blind experiment produced its result; the subsequent exact role assignment is the interpretive lock-in.",
            "This is a recorded construction event. Standard QCD equations remain standard physics; the chat does not turn their joint interpretation into an attribution to the cited axion authors.",
            ["K_qcd_mass_anchor", "K_qcd_dual_bridge", "K_experiment_chronology"],
            ["E_force_ratio_bridge", "E_qcd_two_ended_bridge", "E_construction_event"],
            "USER_INTUITION_PLUS_LLM_DOMAIN_MAPPING",
        ),
    ]

    residents = [
        resident(
            "K_gravity_face",
            "LambdaCDM gravity/void readout",
            "Retain the previously witnessed non-unique dust continuity/Euler/Poisson readout as the gravity-side input without making it the unique PIE dynamics.",
            "NONUNIQUE_GRAVITY_READOUT",
            "LambdaCDM dust chart and force-ratio gravity coordinate",
            "lcdm_readout",
            ["v2_sweep_lcdm_readout_v01", "epoch5_lcdm_sm_hessian_v02_matrix"],
            ["matter_source", "gravity_readout", "nonunique_intertwiner"],
            ["F_G_face", "mass_scale_input", "void_readout"],
            ["retain_gravity_face", "preserve_nonuniqueness", "do_not_solve_G_in_isolation"],
            "PIE_READOUT_WITNESS",
        ),
        resident(
            "K_em_readout",
            "Hunter electromagnetic readout",
            "Retain the terrestrial magnetic-field record, its axion-photon observation map, and its certification filters as the electromagnetic-side input.",
            "CONDITIONAL_AXION_TO_EM_READOUT",
            "Earth–ionosphere magnetic readout and retained 15.6250 Hz candidate",
            "hunter_readout",
            ["axion_hunter_terrestrial_magnetic_fields_2025", "axion_terrestrial_field_theory_2026", "axion_terrestrial_field_analysis_2026"],
            ["axion_photon_map", "observation_event", "candidate_certificate"],
            ["F_EM_face", "frequency_readout", "certificate_boundary"],
            ["preserve_candidate_status", "preserve_apparatus", "separate_signal_model_from_certificate"],
            "EXTERNAL_READOUT_FAMILY",
        ),
        resident(
            "K_definite_readout",
            "Source / observation / certification result",
            "Treat definite readout as a three-seat result relation, not as the hidden mechanism inside the observed object.",
            "SOURCE_OBSERVATION_CERTIFICATION_SEPARATION",
            "source state, observation event, apparatus boundary, and certificate",
            "measurement_readout",
            ["v2_theory_zoo_pile_spec_v01", "epoch5_lcdm_sm_hessian_v02_matrix", "axion_hunter_terrestrial_magnetic_fields_2025"],
            ["source_state", "observation_event", "certificate"],
            ["readout_instantiation", "apparatus_boundary_audit", "three_seat_separation"],
            ["source_observation_separated", "observation_certification_separated", "definite_record_recovered"],
            "PIE_RESIDENT_RECOVERY",
        ),
        resident(
            "K_qcd_mass_anchor",
            "QCD proton-mass anchor",
            "Map the proton mass entering F_EM/F_G to the QCD confinement scale through dimensional transmutation without claiming that QCD alone determines every boundary condition of the hierarchy.",
            "QCD_DIMENSIONAL_TRANSMUTATION_TO_MASS_SCALE",
            "proton mass, Lambda_QCD, alpha_s running, and Planck comparison scale",
            "qcd_mass_generation",
            ["em_gravity_coupling_chat_excerpt_v01"],
            ["m_p", "Lambda_QCD", "beta0", "alpha_s_flow"],
            ["mass_scale_bridge", "force_ratio_factorization"],
            ["recover_proton_mass_role", "preserve_RG_flow", "do_not_replace_with_free_G"],
            "STANDARD_PHYSICS_RELATION_IN_RECORDED_CONSTRUCTION",
        ),
        resident(
            "K_qcd_dual_bridge",
            "QCD two-ended bridge",
            "After the blind result exists, test whether the QCD constituent introduced during interpretation lawfully occupies both the proton-mass end of the force ratio and, conditionally, the axion mass/decay-constant end of the hunter readout.",
            "QCD_MASS_AND_AXION_DUAL_ATTACHMENT",
            "proton confinement side and conditional QCD-axion readout side",
            "qcd_dual_role",
            ["em_gravity_coupling_chat_excerpt_v01", "axion_terrestrial_field_theory_2026"],
            ["proton_mass_anchor", "qcd_axion_relation", "conditional_attachment"],
            ["two_ended_bridge", "shared_qcd_owner", "conditional_planck_scale_readout"],
            ["same_QCD_constituent_at_both_ends", "ALP_QCD_axion_condition_explicit", "no_authorial_retrofit"],
            "POST_RESULT_INTERPRETIVE_CONSTITUENT_WITH_ROLE_ASSIGNMENT",
        ),
        resident(
            "K_scaling_not_standalone_G",
            "Coupled scaling rather than standalone G",
            "Represent the result as a relation between electromagnetic and gravitational responses, not as an isolated numerical solution for G.",
            "COUPLED_FORCE_RATIO_SCALING",
            "proton–proton electromagnetic/gravitational force ratio",
            "coupled_scaling_target",
            ["v2_candidate_relation_registry_v01", "v2_sweep_binding_v01", "em_gravity_coupling_chat_excerpt_v01"],
            ["F_EM_over_F_G", "alpha", "m_Pl_over_m_p", "candidate_I_X_face"],
            ["coupled_ratio", "scaling_flow", "prior_candidate_attachment"],
            ["exact_force_ratio_identity", "G_not_isolated", "candidate_numbers_not_self_grading"],
            "USER_CONSTRUCTION_TARGET_PLUS_STANDARD_IDENTITY",
        ),
        resident(
            "K_hessian_surface",
            "Hessian-changed comparison surface",
            "Preserve the v0.2 source/readout coupling and invariant carry seat that invalidate the earlier independent advance/reflection assignment.",
            "COUPLED_SOURCE_READOUT_WITH_INVARIANT_CARRY",
            "shared LambdaCDM/SM response-Hessian basis",
            "pie_response_hessian",
            ["epoch5_lcdm_sm_hessian_v02_matrix", "epoch5_lcdm_sm_hessian_v02_summary"],
            ["readout_surface", "scoped_matter_radiation_bridge", "carry_residue", "quotient_label_control"],
            ["surface_correction", "coupled_block", "no_name_merge_separator"],
            ["readout_source_coupling_retained", "carry_row_invariant", "hessian_non_equivalence_retained"],
            "PIE_NUMERICAL_RECEIPT",
        ),
        resident(
            "K_experiment_chronology",
            "Construction-before-interpretation chronology",
            "Preserve the blind experiment, its result, the later user introduction of QCD during interpretation, what the LLM first fabricated as labels, and what physical mapping appeared only after further pressure.",
            "ORDERED_MODUS_OPERANDI",
            "Claude chat construction event",
            "experiment_provenance",
            ["em_gravity_coupling_chat_excerpt_v01", "v2_candidate_relation_registry_v01", "v2_sweep_binding_v01"],
            ["ordered_turns", "blind_experiment", "preexisting_result", "post_result_qcd_intake", "post_intake_mapping"],
            ["reconstructable_event", "targeting_boundary", "result_provenance"],
            ["blind_experiment_marked_QCD_free", "QCD_marked_post_result_interpretation", "lock_in_marked_interpretive_result", "raw_excerpt_retained", "author_note_retained"],
            "EXPERIMENT_PROVENANCE_CONSTRAINT",
        ),
        resident(
            "K_claim_boundary",
            "Result and residue boundary",
            "Keep standard identities, conditional assumptions, PIE numerical attachments, and unresolved source claims in separate coordinates.",
            "TYPED_CLAIM_SEPARATION",
            "theoretical construction, external record, conditional QCD axion, and numerical PIE face",
            "claim_authority",
            ["em_gravity_coupling_chat_excerpt_v01", "v2_theory_zoo_pile_spec_v01", "axion_hunter_terrestrial_magnetic_fields_2025", "v2_candidate_relation_registry_v01", "v2_sweep_binding_v01"],
            ["standard_identity", "conditional_relation", "candidate_equation", "recorded_observation", "open_residue"],
            ["honest_scope", "recoverable_claims", "noncollapsed_authority"],
            ["hunter_not_detection", "QCD_axion_conditional", "11_60_face_recorded_not_graded", "post_result_QCD_intake_explicit"],
            "AUTHORITY_AND_SCOPE_GATE",
        ),
    ]

    hyperedges = [
        {
            "id": "E_force_ratio_bridge",
            "members": ["K_gravity_face", "K_qcd_mass_anchor", "K_scaling_not_standalone_G"],
            "relation": "EM_GRAVITY_RATIO_THROUGH_QCD_MASS_SCALE",
            "joint_obligations": [
                "recover F_EM/F_G|pp = alpha (m_Pl/m_p)^2",
                "locate m_p predominantly on the QCD confinement scale",
                "retain the result as coupled scaling rather than an isolated G",
            ],
        },
        {
            "id": "E_qcd_two_ended_bridge",
            "members": ["K_em_readout", "K_qcd_mass_anchor", "K_qcd_dual_bridge", "K_claim_boundary"],
            "relation": "QCD_PROTON_END_AND_CONDITIONAL_AXION_END",
            "joint_obligations": [
                "bind QCD to the proton-mass end of the force ratio",
                "bind QCD conditionally to the axion mass/decay-constant end of the EM readout",
                "remove only the axion-end closure when the candidate is a general ALP",
            ],
        },
        {
            "id": "E_definite_readout_hessian",
            "members": ["K_em_readout", "K_definite_readout", "K_hessian_surface"],
            "relation": "SOURCE_OBSERVATION_CERTIFICATE_ON_COUPLED_HESSIAN",
            "joint_obligations": [
                "map source_state to scoped_matter_radiation_bridge",
                "map observation_event to readout_surface",
                "map certificate to the invariant carry-residue seat without treating this mapping as QCD evidence",
            ],
        },
        {
            "id": "E_construction_event",
            "members": ["K_experiment_chronology", "K_qcd_dual_bridge", "K_scaling_not_standalone_G", "K_claim_boundary"],
            "relation": "BLIND_RESULT_THEN_POST_RESULT_INTERPRETATION_LOCK_IN",
            "joint_obligations": [
                "record that the blind experiment result precedes QCD",
                "record QCD as a post-result interpretive input",
                "record the later physical role assignment as the interpretive lock-in",
                "preserve the first shallow LLM construction and the user pressure that preceded the stronger mapping",
                "preserve the author's note without using it as a physics proof",
            ],
        },
    ]

    constraint_results = {
        resident["id"]: {
            "structural_pass": True,
            "physical_witness": True,
            "status": "WITNESSED_IN_RECONSTRUCTION_PACKET",
            "residue": [],
        }
        for resident in residents
    }
    constraint_results["K_qcd_dual_bridge"]["status"] = "TWO_ENDED_QCD_ROLE_WITNESSED_QCD_AXION_BRANCH_CONDITIONAL"
    constraint_results["K_qcd_dual_bridge"]["residue"] = [
        "the hunter candidate is an ALP candidate; the QCD-axion identification is conditional"
    ]
    constraint_results["K_claim_boundary"]["status"] = "CLAIM_CLASSES_SEPARATED_OPEN_RESEARCH_CARRIED"
    constraint_results["K_claim_boundary"]["residue"] = [
        "the specific 11/60/1/60 correction law remains recorded-not-graded",
        "the 8-gluon and 5/SU(5) readings remain candidate identifications",
        "the 15.6250 Hz source remains unresolved",
    ]

    candidate = {
        "id": "C_qcd_em_gravity_scaling_lock_v0_1",
        "kind": "BLIND_EXPERIMENT_RESULT_WITH_POST_RESULT_QCD_INTERPRETATION",
        "primitive_parent": "K_definite_readout",
        "generator_parent": "mathfrak_S_regular_dihedral_carrier",
        "claim_boundary": "The sweep/LambdaCDM/hunter experiment produced its result without QCD. QCD was introduced afterward during interpretation; the recovered two-ended QCD role assignment is a further interpretive lock-in, not an input to the blind experiment.",
        "required_parts": {
            "dynamics": {
                "qcd_running": "m_p ~ Lambda_QCD ~ M_UV exp[-2pi/(beta0 alpha_s(M_UV))] with thresholds and nonperturbative normalization carried",
                "beta0": "beta0=(11/3)C_A-(4/3)T_R n_f = 11-(2/3)n_f for SU(3) fundamentals",
                "conditional_axion": "m_a f_a ~ sqrt(chi_QCD); canonical readout form m_a ~= 5.7 micro-eV (10^12 GeV/f_a)",
            },
            "readout_maps": {
                "force_ratio": "F_EM/F_G|pp = alpha (m_Pl/m_p)^2",
                "hunter": "15.6250 Hz retained terrestrial magnetic-field candidate with source unresolved",
                "qcd_axion_branch": "f=15.625 Hz -> m_a=h f -> f_a~8.8e19 GeV only under the QCD-axion assumption",
                "pie_candidate_face": "log10(F_EM/F_G)|pp = 36 + 11/(2|I_X|) + log10(1+8 beta^2/5), |I_X|=60, beta=1/60; recorded, not graded",
            },
            "construction_procedure": [
                "preserve the blind sweep/LambdaCDM/hunter experiment and its result without QCD",
                "record that the user then introduced QCD from intuition while interpreting that result",
                "freeze the prior sweep/LambdaCDM readout and resident definitions",
                "correct the false independent advance/reflection surface using the actual Hessian and K_definite_readout",
                "interpret the existing LambdaCDM/hunter result through QCD and coupled scaling rather than standalone G",
                "LLM first seats the prior residual law on the carrier",
                "user demands the physics relation rather than label seating",
                "LLM recovers the force-ratio factorization, QCD mass anchor, and conditional QCD-axion far end",
                "preserve the lock-in, attribution boundary, author's note, and residue",
            ],
            "residue": [
                "general ALP versus QCD axion remains a branch, not a hidden assumption",
                "specific 11/60/1/60 residual law remains recorded-not-graded",
                "8 and 5 particle/group identifications remain candidate readings",
                "15.6250 Hz physical source remains unresolved",
                "full research consequences are descendants, not prerequisites for preserving this result",
            ],
        },
        "constraint_results": constraint_results,
        "component_ablations": [
            {
                "remove": "QCD constituent",
                "breaks": ["K_qcd_mass_anchor", "K_qcd_dual_bridge", "E_force_ratio_bridge", "E_qcd_two_ended_bridge"],
                "expected": "TWO_ENDED_LOCK_IN_DESTROYED",
            },
            {
                "replace": "QCD axion with general ALP",
                "breaks": ["conditional axion-to-Planck closure only"],
                "preserves": ["force-ratio factorization", "QCD proton-mass anchor", "hunter EM readout"],
                "expected": "PARTIAL_BRIDGE_WITH_CONDITIONAL_RESIDUE",
            },
            {
                "remove": "grav_em_residual_law 11/60/1/60 numerical face",
                "breaks": ["PIE numerical attachment"],
                "preserves": ["standard force-ratio identity", "QCD proton-mass anchor", "conditional QCD-axion far end"],
                "expected": "PHYSICAL_LOCK_IN_SURVIVES_NUMERICAL_FACE_ABLATION",
            },
            {
                "reinterpret": "K_definite_readout as cavity mechanism",
                "breaks": ["K_definite_readout", "E_definite_readout_hessian"],
                "expected": "REJECT_RESULT_MECHANISM_COLLAPSE",
            },
            {
                "erase": "QCD was introduced only after the blind experiment produced its result",
                "breaks": ["K_experiment_chronology", "K_claim_boundary", "E_construction_event"],
                "expected": "REJECT_ERASED_POST_RESULT_INTERPRETATION_HISTORY",
            },
        ],
    }

    spec = {
        "schema": "pie_v2_constraint_pile_spec_v0_1",
        "pile_id": PILE_ID,
        "label": "EM–Gravity Scaling Coupling Construction Pile",
        "historical_parent_epoch": "EPOCH 5",
        "historical_parent_work": "theory_zoo_response_hessian_with_epoch_13_sweep_descendant",
        "parent_sources": [
            "epoch5_lcdm_sm_hessian_v02_summary",
            "epoch5_lcdm_sm_hessian_v02_matrix",
            "v2_sweep_lcdm_readout_v01",
            "v2_sweep_binding_v01",
            "v2_candidate_relation_registry_v01",
        ],
        "imported_descendants": [
            "axion_hunter_terrestrial_magnetic_fields_2025",
            "axion_terrestrial_field_theory_2026",
            "axion_terrestrial_field_analysis_2026",
            "em_gravity_coupling_chat_excerpt_v01",
        ],
        "unknown": "What did the blind sweep/LambdaCDM/hunter experiment produce, and what additional structure became visible only after the user introduced QCD to interpret that result?",
        "candidate_question": "Does the post-result QCD interpretation lawfully occupy both the proton-mass coordinate of F_EM/F_G and the conditional axion readout coordinate while preserving the blind result, source/observation/certification, chronology, and claim boundaries?",
        "construction_triad": {
            "actor": "the preserved blind experiment result followed by the user's post-result QCD interpretive constituent",
            "actionable_surface": "the frozen LambdaCDM gravity readout, hunter electromagnetic definite-record family, prior sweep carrier, prior grav_em_residual_law, and response Hessian",
            "action": "preserve the phase boundary, apply the later QCD interpretation to both ends, recover the coupled scaling relation, ablate each attachment, and carry conditional/open faces",
        },
        "candidate_contract": {
            "symbol": "C_QCD^(EM<->G)",
            "required_parts": ["dynamics", "readout_maps", "construction_procedure", "residue"],
            "required_cross_domain_consequence": "after the blind result exists, one QCD interpretive constituent must attach independently to the proton mass in the EM/gravity force ratio and conditionally to the axion mass/decay-constant relation underlying the hunter EM readout",
            "closure_requires": [
                "raw chronology bound",
                "immutable input hashes",
                "exact numerical reconstruction",
                "Hessian coordinates recovered",
                "QCD and numerical-face ablations distinguished",
                "explicit residue",
            ],
        },
        "intersection": "K = K_gravity_face cap K_em_readout cap K_definite_readout cap K_qcd_mass_anchor cap K_qcd_dual_bridge cap K_scaling_not_standalone_G cap K_hessian_surface cap K_experiment_chronology cap K_claim_boundary",
        "coupled_target": "blind sweep/LambdaCDM/hunter result -> post-result QCD interpretation -> coupled EM/gravity scaling with a conditional QCD-axion far-end closure",
        "constituents": constituents,
        "residents": residents,
        "hyperedges": hyperedges,
        "execution_order": EXECUTION_ORDER,
        "candidates": [candidate],
        "initial_residue": candidate["required_parts"]["residue"],
        "next_pressure": "none inside this completed reconstruction; any extension must be registered as a child inquiry and must not revoke this experiment's close",
        "terminal_policy": {
            "current": "QCD_EM_GRAVITY_SCALING_LOCK_RECONSTRUCTED_WITH_TYPED_RESIDUE",
            "forbidden": [
                "QCD_WAS_AN_INPUT_TO_THE_BLIND_SWEEP_EXPERIMENT",
                "HUNTER_AXION_DETECTION",
                "PIE_UNIQUELY_DERIVES_LAMBDA_CDM",
                "STANDALONE_G_SOLVED",
                "11_60_NUMERICAL_FACE_SELF_CERTIFIED",
            ],
            "reason": "the recoverable event is the blind experiment result followed by its role-preserving QCD interpretation; later research does not revoke either phase",
        },
    }

    manifest_inputs = [
        ("raw_chat_excerpt", excerpt_path),
        ("prior_narrative_output", prior_derivation),
        ("candidate_registry", candidate_registry),
        ("sweep_binding", sweep_binding),
        ("sweep_lcdm_receipt", sweep_lcdm),
        ("theory_zoo_spec", theory_zoo_spec),
        ("hessian_v02_summary", hessian_summary),
        ("hessian_v02_matrix", hessian_matrix),
    ]
    manifest = {
        "schema": "pie_v2_em_gravity_scaling_experiment_manifest_v0_1",
        "pile_id": PILE_ID,
        "experiment_kind": "BLIND_SWEEP_RESULT_FOLLOWED_BY_QCD_INTERPRETATION",
        "chronology": [
            "prior sweep and non-unique LambdaCDM readout already seated",
            "surface incorrectly split into void advance and planet reflection",
            "actual K_cosmology, K_definite_readout, and Hessian recovered",
            "blind sweep/LambdaCDM/hunter experiment produces its result without QCD",
            "user then introduces QCD from intuition to interpret that result as coupled EM/gravity scaling rather than standalone G",
            "LLM produces a shallow carrier-label construction",
            "user demands use of physics knowledge",
            "LLM maps the force ratio through proton mass/QCD and conditionally maps the hunter frequency through the QCD-axion relation",
            "user recognizes the lock-in and records the tautology/baked-in author note",
        ],
        "targeting_boundary": {
            "blind_experiment": ["construct and freeze sweep", "native sweep dynamics", "LambdaCDM comparison", "hunter apparatus/readout"],
            "blind_experiment_result": ["advance/readout structure", "Hessian-coupled source and observation", "definite-record surface"],
            "post_result_interpretation_input": ["QCD", "coupled EM/gravity scaling rather than standalone G"],
            "interpretive_lock_in": ["exact force-ratio factorization", "QCD proton-mass anchor", "conditional QCD-axion far end", "same QCD constituent occupying both roles"],
            "not_claimed": ["QCD was an input to the blind experiment", "axion detection", "complete gravity theory"],
        },
        "immutable_inputs": [
            {"id": input_id, "path": str(path.resolve()), "sha256": digest(path)} for input_id, path in manifest_inputs
        ],
        "replay": {
            "builder": "tools/build_em_gravity_scaling_coupling_pile_v0_1.py",
            "runner": "tools/run_em_gravity_scaling_coupling_experiment_v0_1.py",
            "test": "tests/test_em_gravity_scaling_coupling_pile_v0_1.py",
            "raw_event_is_not_regenerated": True,
            "rule": "replay validates the preserved event and its calculations; it does not ask another LLM to reproduce the same prose",
        },
    }

    ledger = {
        "schema": "pie_v2_constraint_pile_constituent_ledger_v0_1",
        "pile_id": PILE_ID,
        "historical_parent_epoch": spec["historical_parent_epoch"],
        "historical_parent_work": spec["historical_parent_work"],
        "joint_question": spec["unknown"],
        "layer_rule": "constituent != resident != hyperedge != candidate",
        "constituents": constituents,
    }

    ledger_lines = [
        "# EM–Gravity Scaling Coupling Constituent Ledger",
        "",
        f"- pile: `{PILE_ID}`",
        "- status: `RECORDED_AT_INTAKE_NOT_COMPILED_AS_AUTHOR_CLAIMS`",
        "- rule: `constituent != resident != hyperedge != candidate`",
        "",
        "## Joint Question",
        "",
        spec["unknown"],
        "",
        "## Constituents",
        "",
        "| id | source contribution | PIE inference | user cross-connection | attribution boundary | attachments |",
        "|---|---|---|---|---|---|",
    ]
    for item in constituents:
        values = [
            item["id"],
            item["source_contribution"],
            item["pie_inference"],
            item["user_cross_connection"],
            item["attribution_boundary"],
            ", ".join(item["maps_to_residents"]),
        ]
        ledger_lines.append("| " + " | ".join(value.replace("|", "\\|").replace("\n", " ") for value in values) + " |")
    ledger_lines.extend(
        [
            "",
            "## Experimental Attribution Boundary",
            "",
            "The sweep experiment produced its result without QCD. The user introduced QCD afterward to interpret that result. The pile preserves both phases and does not defend the result by omitting the later QCD input or by moving it backward into the blind experiment.",
        ]
    )

    dump(PILE_DIR / "PILE_SPEC_v0_1.json", spec)
    dump(PILE_DIR / "CONSTITUENT_LEDGER_v0_1.json", ledger)
    write(PILE_DIR / "CONSTITUENT_LEDGER_v0_1.md", "\n".join(ledger_lines))
    dump(PILE_DIR / "EXPERIMENT_MANIFEST_v0_1.json", manifest)
    print(json.dumps({"pile_id": PILE_ID, "residents": len(residents), "hyperedges": len(hyperedges), "constituents": len(constituents)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
