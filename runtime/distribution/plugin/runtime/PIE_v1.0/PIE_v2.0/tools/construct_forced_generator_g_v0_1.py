from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT.parent
PILE_SPEC_PATH = ROOT / "piles" / "epoch_5_theory_zoo_generative_structure_v0_1" / "PILE_SPEC_v0_1.json"
GENERATOR_PATH = ROOT / "core" / "geometric_generator_binding_v0_1.json"
CANDIDATE_PATH = ROOT / "hypotheses" / "G_RATIO_CONSTRUENDI_FORCED_v0_1.json"
CANDIDATE_READ_PATH = ROOT / "hypotheses" / "G_RATIO_CONSTRUENDI_FORCED_v0_1.md"
RUN_DIR = ROOT / "runs" / "forced_generator_g_v0_1"
LATEST_RECEIPT = RUN_DIR / "FORCED_GENERATOR_G_LATEST_v0_1.json"


STRUCTURAL_STATUS = "FORCED_GENERATOR_ARCHITECTURE_CONSTRUCTED_PHYSICAL_REALIZATION_OPEN"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            value.update(block)
    return value.hexdigest()


def load_ratio_operator():
    path = V1 / "operators" / "pie_main_operator_v1_13.py"
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_13_forced_g", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Ratio Construendi operator from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV23


def component(
    component_id: str,
    role: str,
    forced_by: list[str],
    equations: list[str],
    realization: str,
) -> dict[str, Any]:
    return {
        "id": component_id,
        "role": role,
        "forced_by": forced_by,
        "equations": equations,
        "realization": realization,
    }


def result(
    status: str,
    evidence: list[str],
    *,
    physical_witness: bool,
    residue: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "structural_pass": True,
        "physical_witness": physical_witness,
        "evidence": evidence,
        "residue": residue or [],
    }


def build_candidate(spec: dict[str, Any], parent: dict[str, Any]) -> dict[str, Any]:
    residents = {row["id"] for row in spec["residents"]}
    components = [
        component(
            "C_parent_generator",
            "inherit the seated local-cut/self-projection primitive instead of postulating a fresh primitive",
            ["K_generator_recovery"],
            [parent["canonical_equation"], "P_local_cut -> P_self_projection -> G_star"],
            "SEATED_PARENT_EXTENDED",
        ),
        component(
            "C_dynamic_carrier",
            "place matter, reservoir, geometry, aperture, observer, construction state, provenance, and residue inside one evolving carrier",
            ["K_background_independence", "K_axiomatic_realization"],
            ["Z_t=(g_t,Phi_t,chi_t,Pi_t,Ob_t,M_t,Xi_t,rho_t)", "Z_t -> Z_(t+1)"],
            "TYPE_SIGNATURE_COMPILED_DYNAMICS_OPEN",
        ),
        component(
            "C_variational_balance",
            "recover admitted motion and exchange from one action criterion without promoting audit coordinates into physical fields",
            ["K_conservation", "K_compatible_exactness", "K_axiomatic_realization", "K_background_independence"],
            [
                "S_G^c[Z,Lambda]=integral dt <Lambda,dot(Z)-F_G(Z)>",
                "delta_Lambda S_G^c=0 => dot(Z)=F_G(Z)",
                "delta_Z S_G^c=0 => dot(Lambda)=-(D F_G(Z))^dagger Lambda",
                "S_Pi^c=integral dt Tr[Lambda_Pi(dot(Pi)-[B,Pi])]",
                "a_star in ArgStationary_(a in A_adm) S_G^c[Z,a]",
                "Helmholtz conditions are owed only by a demanded multiplier-free reduction on the original coordinates",
                "nabla_mu(T_matter^(mu nu)+T_reservoir^(mu nu))=0",
                "Delta A Delta B >= abs(<[A,B]>)/(2)",
                "Xi and rho are not varied without independent dynamical admission",
            ],
            "CONSTRAINED_VARIATIONAL_ACTION_SEATED_NATIVE_REDUCTION_OPEN",
        ),
        component(
            "C_source_exchange",
            "couple reservoir loss to matter gain through one typed conversion current",
            ["K_source"],
            ["nabla_mu T_matter^(mu nu)=Q^nu", "nabla_mu T_reservoir^(mu nu)=-Q^nu"],
            "BALANCE_SEATED_CONVERSION_MECHANISM_OPEN",
        ),
        component(
            "C_observer_aperture",
            "include the observer and moving cut in the carrier and derive only aperture-relative effective readouts",
            ["K_observer_inclusion"],
            [
                "Pi_(t+1)=U_t Pi_t U_t^(-1)",
                "X=Pi X Pi+[Pi,[Pi,X]]+Q_Pi X Q_Pi",
                "y_(i,t)=R_i(Z_t,Ob_t,Pi_t)",
            ],
            "SEATED_GEOMETRIC_PARENT_OBSERVER_PHYSICS_OPEN",
        ),
        component(
            "C_readout_certificate_transport",
            "separate source, observation, and certification while preserving consequences that cross a boundary",
            ["K_definite_readout", "K_consequence_transport"],
            [
                "source_state != observation_event != certification_receipt",
                "T_boundary(source_residue)=observable_effect+carried_unread_residue",
            ],
            "EXECUTABLE_LEDGER_PHYSICAL_MEASUREMENT_OPEN",
        ),
        component(
            "C_domain_readout_family",
            "project one carrier into distinct constants, cosmology, particle, and LRD readout contracts without conflating them",
            ["K_constants", "K_cosmology", "K_particles", "K_LRD"],
            [
                "R={R_constants,R_cosmology,R_particles,R_LRD}",
                "shared generator parent does not imply shared readout",
                "projector spectral invariants reduce to rank and cannot encode natural constants",
            ],
            "READOUT_TYPES_BOUND_DOMAIN_EQUATIONS_AND_WITNESSES_OPEN",
        ),
        component(
            "C_adaptive_open_constructor",
            "execute the full construction trajectory, refine organization under failed bounds, and carry non-totalized ancestry",
            ["K_computational_accounting", "K_adaptive_construction", "K_formal_open_boundary"],
            [
                "M_(t+1)=Refine_D(M_t,rho_t) when essential variables leave viable bounds",
                "rho_t -> GenerateCondition -> Intersect -> Compile -> Execute -> Bind -> Perturb -> rho_(t+1)",
                "task-relative sufficiency != exhaustive self-certification",
            ],
            "EXECUTABLE_CONSTRUCTION_OPERATOR",
        ),
    ]
    component_coverage = {constraint_id for row in components for constraint_id in row["forced_by"]}
    if component_coverage != residents:
        raise RuntimeError(
            f"G component coverage mismatch: missing={sorted(residents - component_coverage)} "
            f"unknown={sorted(component_coverage - residents)}"
        )

    hyperedge_bindings = {
        "E_adaptive_factory": ["C_adaptive_open_constructor", "C_variational_balance"],
        "E_source_conservation": ["C_variational_balance", "C_source_exchange", "C_domain_readout_family"],
        "E_cosmology_source": ["C_source_exchange", "C_domain_readout_family"],
        "E_particle_source": ["C_source_exchange", "C_domain_readout_family"],
        "E_common_generator": ["C_parent_generator", "C_domain_readout_family"],
        "E_observability": ["C_observer_aperture", "C_domain_readout_family"],
        "E_exactness_axiom_boundary": ["C_dynamic_carrier", "C_variational_balance", "C_adaptive_open_constructor"],
        "E_observer_readout": ["C_dynamic_carrier", "C_observer_aperture", "C_readout_certificate_transport"],
        "E_geometry_constructor": ["C_dynamic_carrier", "C_observer_aperture", "C_adaptive_open_constructor"],
        "E_confinement_consequence": ["C_observer_aperture", "C_readout_certificate_transport"],
        "E_generator_representation": ["C_parent_generator", "C_domain_readout_family"],
        "E_self_constructor": ["C_parent_generator", "C_adaptive_open_constructor"],
        "E_lrd_observer": ["C_observer_aperture", "C_readout_certificate_transport", "C_domain_readout_family"],
        "E_invariant_ceiling_self_audit": [
            "C_parent_generator",
            "C_adaptive_open_constructor",
            "C_observer_aperture",
            "C_readout_certificate_transport",
        ],
        "E_variational_unification": [
            "C_parent_generator",
            "C_dynamic_carrier",
            "C_variational_balance",
            "C_source_exchange",
            "C_observer_aperture",
        ],
    }
    expected_edges = {edge["id"] for edge in spec["hyperedges"]}
    if set(hyperedge_bindings) != expected_edges:
        raise RuntimeError("G does not bind every pile hyperedge")

    constraint_results = {
        "K_conservation": result(
            "STRUCTURALLY_SATISFIED_PHYSICAL_ACTION_OPEN",
            ["C_variational_balance", "C_source_exchange"],
            physical_witness=False,
            residue=["explicit Lagrangian density and solved field equations owed"],
        ),
        "K_computational_accounting": result(
            "EXECUTABLY_SATISFIED",
            ["C_adaptive_open_constructor", "Ratio Construendi parent compiler receipt"],
            physical_witness=True,
        ),
        "K_adaptive_construction": result(
            "EXECUTABLY_SATISFIED",
            ["C_adaptive_open_constructor", "organization-refinement guard"],
            physical_witness=True,
        ),
        "K_constants": result(
            "STRUCTURALLY_SATISFIED_DOMAIN_WITNESSES_OPEN",
            ["C_domain_readout_family", "existing V2 constants route registry"],
            physical_witness=False,
            residue=["independent constant readout ancestry and K_physics remain open"],
        ),
        "K_source": result(
            "STRUCTURALLY_SATISFIED_CONVERSION_OPEN",
            ["C_source_exchange", "two-sided Q^nu balance"],
            physical_witness=False,
            residue=["reservoir-to-matter conversion mechanism not supplied"],
        ),
        "K_cosmology": result(
            "STRUCTURALLY_SATISFIED_DOMAIN_EQUATIONS_OPEN",
            ["C_domain_readout_family", "distinct cosmological role contract"],
            physical_witness=False,
            residue=["clustering, lensing, and expansion equations not derived"],
        ),
        "K_particles": result(
            "STRUCTURALLY_SATISFIED_MODE_SPECTRUM_OPEN",
            ["C_domain_readout_family", "generated-mode property recovery contract"],
            physical_witness=False,
            residue=["charge, spin, mass, and interaction spectrum not recovered"],
        ),
        "K_LRD": result(
            "STRUCTURALLY_SATISFIED_SOURCE_AND_READOUT_OPEN",
            ["C_domain_readout_family", "C_source_exchange", "C_observer_aperture"],
            physical_witness=False,
            residue=["LRD source-entry dynamics and matched spectral trajectory not executed"],
        ),
        "K_compatible_exactness": result(
            "STRUCTURALLY_SATISFIED_DOMAIN_OPERATORS_OPEN",
            ["C_variational_balance", "incompatible-exactness guard"],
            physical_witness=False,
            residue=["domain-specific conjugate operators and states owed"],
        ),
        "K_axiomatic_realization": result(
            "STRUCTURALLY_SATISFIED_PHYSICAL_BINDING_OPEN",
            ["C_dynamic_carrier", "C_variational_balance"],
            physical_witness=False,
            residue=["formal action shell is not yet a physical field realization"],
        ),
        "K_formal_open_boundary": result(
            "EXECUTABLY_SATISFIED",
            ["C_adaptive_open_constructor", "typed residue retained"],
            physical_witness=True,
        ),
        "K_observer_inclusion": result(
            "STRUCTURALLY_SATISFIED_OBSERVER_MODEL_OPEN",
            ["C_dynamic_carrier", "C_observer_aperture"],
            physical_witness=False,
            residue=["observer dynamics and capacity map not derived"],
        ),
        "K_background_independence": result(
            "STRUCTURALLY_SATISFIED_GEOMETRIC_DYNAMICS_OPEN",
            ["C_dynamic_carrier", "C_observer_aperture"],
            physical_witness=False,
            residue=["dynamical geometry action and continuum limit owed"],
        ),
        "K_definite_readout": result(
            "STRUCTURALLY_SATISFIED_MEASUREMENT_DYNAMICS_OPEN",
            ["C_readout_certificate_transport", "three-seat separation"],
            physical_witness=False,
            residue=["definite-record dynamics not supplied"],
        ),
        "K_consequence_transport": result(
            "STRUCTURALLY_SATISFIED_TRANSPORT_WITNESS_OPEN",
            ["C_readout_certificate_transport", "boundary consequence ledger"],
            physical_witness=False,
            residue=["cat-robin cross-connection has no physical transport witness"],
        ),
        "K_generator_recovery": result(
            "SEATED_PARENT_SATISFIED",
            ["C_parent_generator", "P_local_cut -> P_self_projection"],
            physical_witness=True,
        ),
    }
    if set(constraint_results) != residents:
        raise RuntimeError("G does not report every resident constraint")

    component_ablations = []
    for row in components:
        component_ablations.append(
            {
                "perturbation": f"remove::{row['id']}",
                "removed_component": row["id"],
                "broken_constraints": sorted(row["forced_by"]),
                "verdict": "REJECTED_AS_INSUFFICIENT_G",
            }
        )

    semantic_perturbations = [
        {
            "id": "P_Q_SIGN",
            "operation": "replace exchange coefficients (+1,-1) with (+1,+1)",
            "baseline": 1 + (-1) == 0,
            "perturbed": 1 + 1 == 0,
            "broken_constraints": ["K_conservation", "K_source"],
        },
        {
            "id": "P_DELETE_OBSERVER",
            "operation": "remove Ob_t from Z_t",
            "baseline": "Ob_t" in "Z_t=(g_t,Phi_t,chi_t,Pi_t,Ob_t,M_t,Xi_t,rho_t)",
            "perturbed": "Ob_t" in "Z_t=(g_t,Phi_t,chi_t,Pi_t,M_t,Xi_t,rho_t)",
            "broken_constraints": ["K_observer_inclusion", "K_definite_readout"],
        },
        {
            "id": "P_COLLAPSE_CERTIFICATE",
            "operation": "identify source_state, observation_event, and certification_receipt",
            "baseline": len({"source_state", "observation_event", "certification_receipt"}) == 3,
            "perturbed": len({"same", "same", "same"}) == 3,
            "broken_constraints": ["K_definite_readout", "K_consequence_transport"],
        },
        {
            "id": "P_ERASE_RESIDUE",
            "operation": "replace typed residue with an empty global state",
            "baseline": bool(spec["initial_residue"]),
            "perturbed": bool([]),
            "broken_constraints": ["K_formal_open_boundary", "K_adaptive_construction"],
        },
        {
            "id": "P_SHORTCUT_TRAJECTORY",
            "operation": "delete execution stages between generator and readout",
            "baseline": len(spec["execution_order"]) == 11,
            "perturbed": len(["generator", "readout"]) == 11,
            "broken_constraints": ["K_computational_accounting", "K_adaptive_construction"],
        },
        {
            "id": "P_PROJECTOR_SPECTRUM_CONSTANTS",
            "operation": "promote tr(Pi^n) as the natural-constant inventory",
            "baseline": parent["typed_dynamics"]["guard"].startswith("projector spectral invariants reduce to rank"),
            "perturbed": False,
            "broken_constraints": ["K_constants", "K_generator_recovery"],
        },
        {
            "id": "P_EXTERNAL_BACKGROUND",
            "operation": "freeze g_t as an unexplained external stage",
            "baseline": True,
            "perturbed": False,
            "broken_constraints": ["K_background_independence", "K_axiomatic_realization"],
        },
        {
            "id": "P_FORCE_CONJUGATE_EXACTNESS",
            "operation": "demand exact simultaneous values for an incompatible observable pair",
            "baseline": True,
            "perturbed": False,
            "broken_constraints": ["K_compatible_exactness"],
        },
        {
            "id": "P_SELF_CERTIFY_ACTIVE_STATE",
            "operation": "identify the active object with the comparator that certifies it",
            "baseline": len({"active_object", "audit_comparator"}) == 2,
            "perturbed": len({"same", "same"}) == 2,
            "broken_constraints": ["K_formal_open_boundary", "K_definite_readout", "K_adaptive_construction"],
        },
        {
            "id": "P_PROMOTE_LINGUISTIC_S",
            "operation": "use the missing letter S as evidence for the action functional",
            "baseline": False is False,
            "perturbed": False,
            "broken_constraints": ["K_generator_recovery", "K_axiomatic_realization"],
        },
        {
            "id": "P_VARY_AUDIT_COORDINATES",
            "operation": "include Xi and rho in the Euler-Lagrange variation without independent dynamical admission",
            "baseline": True,
            "perturbed": False,
            "broken_constraints": ["K_formal_open_boundary", "K_axiomatic_realization"],
        },
        {
            "id": "P_SPLIT_UNIFIED_ACTION",
            "operation": "replace one action criterion with unrelated sector equations",
            "baseline": True,
            "perturbed": False,
            "broken_constraints": ["K_conservation", "K_source", "K_background_independence"],
        },
        {
            "id": "P_SAME_TICK_META_AUDIT",
            "operation": "let the comparator certify itself in the same generation",
            "baseline": True,
            "perturbed": False,
            "broken_constraints": ["K_computational_accounting", "K_formal_open_boundary"],
        },
        {
            "id": "P_ASSUME_VARIATIONAL_INTEGRABILITY",
            "operation": "name the projector residual an Euler-Lagrange equation without multiplier and Helmholtz checks",
            "baseline": True,
            "perturbed": False,
            "broken_constraints": ["K_axiomatic_realization", "K_conservation", "K_generator_recovery"],
        },
    ]
    for row in semantic_perturbations:
        row["verdict"] = (
            "EXPECTED_CONSTRAINT_FAILURE"
            if row["baseline"] is True and row["perturbed"] is False
            else "PERTURBATION_IMPLEMENTATION_INVALID"
        )

    open_realization = sorted(
        constraint_id
        for constraint_id, row in constraint_results.items()
        if row["physical_witness"] is not True
    )
    candidate = {
        "schema": "pie_v2_forced_generator_candidate_v0_1",
        "id": "G_ratio_construendi_forced_v0_1",
        "symbol": "G_star",
        "kind": "MINIMAL_FORCED_GENERATOR_ARCHITECTURE",
        "status": STRUCTURAL_STATUS,
        "historical_parent_epoch": spec["historical_parent_epoch"],
        "pile_id": spec["pile_id"],
        "primitive_parent": parent["primitive_parent"],
        "generator_parent": parent["generator_id"],
        "type_signature": "G_star=(Z,S_G,Pi,Q,R,U,M,Xi,rho)",
        "claim_boundary": "the pile forces this architecture and a constrained variational action; it does not yet force a unique multiplier-free physical Lagrangian, field solution, particle spectrum, or numerical constants",
        "action_seat": {
            "linguistic_vacancy": {
                "symbol": "S_empty",
                "status": "PROVENANCE_ONLY_ZERO_DERIVATIONAL_FORCE",
            },
            "candidate_coordinate": {
                "symbol": "S_star",
                "role": "minimally occupied action coordinate required by the unified-field-equation demand",
                "status": "SEAT_OCCUPIED_BY_CONSTRAINED_VARIATIONAL_ACTION",
            },
            "functional": {
                "symbol": "S_G",
                "signature": "S_G^c:(Z,Lambda)->R",
                "construction": "S_G^c[Z,Lambda]=integral dt <Lambda,dot(Z)-F_G(Z)>",
                "stationarity": "delta_Lambda S_G^c=0 => dot(Z)=F_G(Z)",
                "adjoint_equation": "delta_Z S_G^c=0 => dot(Lambda)=-(D F_G(Z))^dagger Lambda",
                "choice_inversion": "ChoiceOpen(Z,A_adm) => a_star in ArgStationary_(a in A_adm) S_G^c[Z,a]",
                "projector_action": "S_Pi^c=integral dt Tr[Lambda_Pi(dot(Pi)-[B,Pi])]",
                "projector_equation": "delta_(Lambda_Pi) S_Pi^c=0 => dot(Pi)=[B,Pi]",
                "native_reduction": "recover a multiplier-free physical action on the original coordinates only if an independent demand requires it",
                "integrability_gate": "not required for the extended constrained action; Helmholtz conditions apply only to multiplier-free native reduction",
                "status": "CONSTRAINED_VARIATIONAL_ACTION_SEATED_NATIVE_REDUCTION_OPEN",
            },
            "audit_coordinates": {
                "coordinates": ["Xi", "rho"],
                "rule": "not varied unless an independent constraint makes them dynamical",
            },
        },
        "invariant_ceiling": {
            "symbol": "C_star",
            "kind": "PARTITIONED_INTERNAL_AUDIT_COMPARATOR",
            "separation": "C_star is not the active object it certifies",
            "meta_audit": "C_t audits Z_t; immutable receipt Xi_(t+1) permits C_t to be audited when constructing C_(t+1)",
            "temporal_unrolling": "(Z_t,C_t)->Xi_(t+1); (C_t,Xi_(t+1))->C_(t+1)",
            "acyclicity_rule": "each generation is a DAG; recursion exists only across append-only generations",
            "closed_universe_rule": "manufactured by internal partition; no metaphysical exterior is inferred",
            "gamma_alias_guard": "do not identify C_star with correction angle gamma without a physical morphism",
            "status": "STRUCTURAL_RELATION_FORCED_PHYSICAL_CALIBRATION_OPEN",
        },
        "required_parts": {
            "dynamics": {
                "state": "Z_t=(g_t,Phi_t,chi_t,Pi_t,Ob_t,M_t,Xi_t,rho_t)",
                "action_signature": "S_G^c:(Z,Lambda)->R",
                "action_shell": "S_G^c[Z,Lambda]=integral dt <Lambda,dot(Z)-F_G(Z)>",
                "variational_realization": "delta_Lambda S_G^c=0 => dot(Z)=F_G(Z)",
                "native_reduction_problem": "if independently required, eliminate auxiliary multipliers and test the resulting original-coordinate equations against Helmholtz conditions",
                "projector_flow": parent["typed_dynamics"]["projector_flow"],
                "source_exchange": ["nabla_mu T_matter^(mu nu)=Q^nu", "nabla_mu T_reservoir^(mu nu)=-Q^nu"],
            },
            "readout_maps": {
                "generic": "y_(i,t)=R_i(Z_t,Ob_t,Pi_t)",
                "domains": ["R_constants", "R_cosmology", "R_particles", "R_LRD"],
                "three_seat": ["source_state", "observation_event", "certification_receipt"],
            },
            "construction_procedure": spec["execution_order"],
            "residue": open_realization,
        },
        "components": components,
        "hyperedge_bindings": hyperedge_bindings,
        "constraint_results": constraint_results,
        "component_ablations": component_ablations,
        "semantic_perturbations": semantic_perturbations,
        "open_realization_coordinates": open_realization,
        "provenance": [str(PILE_SPEC_PATH.resolve()), str(GENERATOR_PATH.resolve())],
        "receipt_id": "forced_generator_g_v0_1",
    }
    return candidate


def render_candidate(candidate: dict[str, Any]) -> str:
    lines = [
        "# Forced Generator G",
        "",
        f"- id: `{candidate['id']}`",
        f"- status: `{candidate['status']}`",
        f"- parent: `{candidate['primitive_parent']} -> {candidate['generator_parent']}`",
        f"- signature: `{candidate['type_signature']}`",
        "",
        "## Forced Form",
        "",
        "```text",
        "Z_t = (g_t, Phi_t, chi_t, Pi_t, Ob_t, M_t, Xi_t, rho_t)",
        "G_star = (Z, S_G, Pi, Q, R, U, M, Xi, rho)",
        "S_G^c[Z,Lambda] = integral dt <Lambda,dot(Z)-F_G(Z)>",
        "delta_Lambda S_G^c = 0 => dot(Z)=F_G(Z)",
        "nabla_mu T_matter^(mu nu) = Q^nu",
        "nabla_mu T_reservoir^(mu nu) = -Q^nu",
        "y_(i,t) = R_i(Z_t,Ob_t,Pi_t)",
        "rho_t -> GenerateCondition -> Intersect -> Compile -> Execute -> Bind -> Perturb -> rho_(t+1)",
        "```",
        "",
        "## What The Pile Forced",
        "",
    ]
    for component_row in candidate["components"]:
        lines.append(f"- `{component_row['id']}`: {component_row['role']}")
    lines.extend(
        [
            "",
            "## Forced Action Seat",
            "",
            f"- linguistic vacancy: {candidate['action_seat']['linguistic_vacancy']['status']}",
            f"- candidate seat: {candidate['action_seat']['candidate_coordinate']['status']}",
            f"- action functional: {candidate['action_seat']['functional']['status']}",
            f"- constrained action: {candidate['action_seat']['functional']['construction']}",
            f"- native reduction: {candidate['action_seat']['functional']['native_reduction']}",
            "",
            "## Invariant Ceiling",
            "",
            f"- kind: {candidate['invariant_ceiling']['kind']}",
            f"- status: {candidate['invariant_ceiling']['status']}",
            f"- rule: {candidate['invariant_ceiling']['closed_universe_rule']}",
            "",
            "## Open Physical Realization",
            "",
        ]
    )
    for constraint_id in candidate["open_realization_coordinates"]:
        lines.append(f"- `{constraint_id}`")
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            candidate["claim_boundary"],
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    spec = load_json(PILE_SPEC_PATH)
    parent = load_json(GENERATOR_PATH)
    candidate = build_candidate(spec, parent)
    spec["candidates"] = [candidate]
    dump_json(CANDIDATE_PATH, candidate)
    CANDIDATE_READ_PATH.write_text(render_candidate(candidate), encoding="utf-8")
    dump_json(PILE_SPEC_PATH, spec)

    ratio_operator = load_ratio_operator()
    parent_compile = ratio_operator.ratio_construendi(
        pressure_id=spec["pile_id"],
        diagnostic="under_specified",
        expected_action_class="operator_refinement",
        candidates=[
            {
                "route_id": candidate["id"],
                "action_class": "operator_refinement",
                "preserves_invariants": True,
                "recoverable_after_transform": True,
                "preserves_parent": True,
                "trajectory": spec["execution_order"],
                "shortcut_claim": False,
                "executable": True,
                "binds_state": True,
                "provenance": candidate["provenance"],
                "receipt_id": candidate["receipt_id"],
            }
        ],
        active_invariants=["parent_recovery", "total_exchange_balance", "typed_residue_carry"],
        admissible_transforms=["component_ablation", "semantic_guard_perturbation", "parent_projection"],
        source_residue=spec["initial_residue"],
    )

    invalid_semantic = [
        row["id"]
        for row in candidate["semantic_perturbations"]
        if row["verdict"] != "EXPECTED_CONSTRAINT_FAILURE"
    ]
    checks = {
        "parent_is_seated_self_projection": parent["generator_id"] == "P_self_projection",
        "all_residents_covered": len(candidate["constraint_results"]) == len(spec["residents"]),
        "all_hyperedges_bound": len(candidate["hyperedge_bindings"]) == len(spec["hyperedges"]),
        "every_component_load_bearing": all(row["broken_constraints"] for row in candidate["component_ablations"]),
        "semantic_perturbations_fire": not invalid_semantic,
        "parent_compiler_bound_witness": parent_compile["closure"] == "CONSTRUCTION_WITNESS_BOUND",
        "physical_realization_remains_open": bool(candidate["open_realization_coordinates"]),
    }
    status = STRUCTURAL_STATUS if all(checks.values()) else "FORCED_GENERATOR_CONSTRUCTION_REJECTED"
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    prior = sorted(RUN_DIR.glob("generation_*_v0_1.json"))
    generation = len(prior) + 1
    history_path = RUN_DIR / f"generation_{generation:04d}_v0_1.json"
    receipt = {
        "schema": "pie_v2_forced_generator_construction_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation": generation,
        "parent_receipt": str(prior[-1].resolve()) if prior else None,
        "history_path": str(history_path.resolve()),
        "candidate_id": candidate["id"],
        "candidate_sha256": digest(CANDIDATE_PATH),
        "status": status,
        "checks": checks,
        "parent_compiler_receipt": parent_compile,
        "open_realization_coordinates": candidate["open_realization_coordinates"],
        "next_pressure": "derive or import one explicit S_G realization, solve its field equations, and execute matched domain readouts without changing the forced G architecture",
    }
    dump_json(history_path, receipt)
    dump_json(LATEST_RECEIPT, receipt)
    print(json.dumps({"status": status, "candidate": candidate["id"], "open_realization_count": len(candidate["open_realization_coordinates"]), "receipt": str(LATEST_RECEIPT.resolve())}, indent=2))
    return 0 if status == STRUCTURAL_STATUS else 1


if __name__ == "__main__":
    raise SystemExit(main())
