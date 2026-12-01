from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "reorganization_v0_1"


def load(relative_path: str):
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            digest.update(block)
    return digest.hexdigest()


def close(left: float, right: float, tolerance: float = 1e-10) -> bool:
    return math.isclose(left, right, rel_tol=tolerance, abs_tol=tolerance)


def main() -> int:
    checks = []

    def record(check_id: str, passed: bool, detail):
        checks.append(
            {
                "check_id": check_id,
                "status": "CHECK_VALID" if passed else "CHECK_FAILED",
                "detail": detail,
            }
        )

    snapshot = load("provenance/v1_source_snapshot_v0_1.json")
    hash_failures = []
    for source in snapshot["sources"]:
        path = Path(source["absolute_path"])
        actual = sha256(path) if path.is_file() else None
        if actual != source["sha256"]:
            hash_failures.append(source["relative_path"])
    record("V1_SOURCE_HASHES", not hash_failures, hash_failures)

    parsed = []
    parse_failures = []
    for path in ROOT.rglob("*.json"):
        if path.name == "VALIDATION_RECEIPT_v0_1.json":
            continue
        try:
            json.loads(path.read_text(encoding="utf-8-sig"))
            parsed.append(str(path.relative_to(ROOT)))
        except Exception as error:
            parse_failures.append({"path": str(path), "error": repr(error)})
    record("JSON_PARSE", not parse_failures, {"parsed_count": len(parsed), "failures": parse_failures})

    generator = load("core/geometric_generator_binding_v0_1.json")
    record(
        "GENERATOR_PARENT",
        generator["generator_id"] == "P_self_projection"
        and generator["primitive_parent"] == "P_local_cut",
        {
            "generator": generator["generator_id"],
            "parent": generator["primitive_parent"],
        },
    )

    ratio_contract = load("architecture/ratio_construendi_workspace_contract_v0_1.json")
    grammar_path = Path(ratio_contract["grammar_path"])
    record(
        "RATIO_CONSTRUENDI_WORKSPACE_CONTRACT",
        ratio_contract["normative"] is True
        and grammar_path.is_file()
        and sha256(grammar_path) == ratio_contract["grammar_sha256"]
        and ratio_contract["workspace_roles"]["piles"] == "active inquiries and their typed cross-domain relations"
        and ratio_contract["workspace_roles"]["runtime"].startswith("downstream consumers"),
        {
            "normative": ratio_contract["normative"],
            "grammar_path": str(grammar_path),
        },
    )

    pile_registry = load("piles/registry/constraint_pile_registry_v0_1.json")
    pile_entry = pile_registry["piles"][0]
    pile_spec = load(pile_entry["spec_path"])
    expected_constraints = {
        "K_conservation",
        "K_computational_accounting",
        "K_adaptive_construction",
        "K_constants",
        "K_source",
        "K_cosmology",
        "K_particles",
        "K_LRD",
        "K_compatible_exactness",
        "K_axiomatic_realization",
        "K_formal_open_boundary",
        "K_observer_inclusion",
        "K_background_independence",
        "K_definite_readout",
        "K_consequence_transport",
        "K_generator_recovery",
    }
    resident_ids = {resident["id"] for resident in pile_spec["residents"]}
    record(
        "EPOCH_5_THEORY_ZOO_PILE_ASSOCIATION",
        pile_spec["historical_parent_epoch"] == "EPOCH 5"
        and pile_spec["historical_parent_work"] == "theory_zoo"
        and resident_ids == expected_constraints,
        {
            "historical_parent_epoch": pile_spec["historical_parent_epoch"],
            "historical_parent_work": pile_spec["historical_parent_work"],
            "resident_ids": sorted(resident_ids),
        },
    )

    constituents = {item["id"]: item for item in pile_spec["constituents"]}
    mapped_residents = {
        resident_id
        for item in constituents.values()
        for resident_id in item["maps_to_residents"]
    }
    record(
        "CONSTRAINT_PILE_CONSTITUENT_ATTRIBUTION",
        len(constituents) == 25
        and all(item["intake_status"] == "RECORDED_NOT_COMPILED_DIRECTLY" for item in constituents.values())
        and mapped_residents == resident_ids
        and constituents["heisenberg_uncertainty"]["maps_to_residents"] == ["K_compatible_exactness"]
        and "K_axiomatic_realization" in constituents["hilbert_axiomatization"]["maps_to_residents"]
        and "K_formal_open_boundary" in constituents["godel_incompleteness"]["maps_to_residents"]
        and constituents["blake_caged_robin"]["provenance_class"] == "LITERARY_SOURCE_PLUS_USER_CROSS_CONNECTION"
        and "E_invariant_ceiling_self_audit"
        in constituents["invariant_ceiling_ouroboros"]["maps_to_hyperedges"]
        and "E_variational_unification"
        in constituents["action_seat_inverse_variational"]["maps_to_hyperedges"]
        and constituents["axion_hunter_terrestrial_magnetic_fields_2025"]["provenance_class"]
        == "PRIMARY_EMPIRICAL_PREDATOR"
        and constituents["axion_terrestrial_field_theory_2026"]["provenance_class"]
        == "THEORY_DESCENDANT_OF_EMPIRICAL_HUNT"
        and constituents["axion_terrestrial_field_analysis_2026"]["provenance_class"]
        == "ANALYSIS_DESCENDANT_OF_EMPIRICAL_HUNT",
        {
            "constituent_count": len(constituents),
            "mapped_residents": sorted(mapped_residents),
        },
    )

    pile_sources = load("provenance/constraint_pile_source_snapshot_v0_1.json")
    pile_source_failures = []
    for source in pile_sources["sources"]:
        path = Path(source["absolute_path"])
        actual = sha256(path) if path.is_file() else None
        if actual != source["sha256"]:
            pile_source_failures.append(source["source_id"])
    record(
        "CONSTRAINT_PILE_SOURCE_HASHES",
        not pile_source_failures and not pile_sources["missing_required_sources"],
        pile_source_failures,
    )

    pile_receipt = load(pile_entry["receipt_path"])
    valere_rows = pile_receipt["valere"]
    record(
        "CONSTRAINT_PILE_FACTORY_EXECUTION",
        pile_receipt["closure"] == "CONSTRAINT_PILE_STRUCTURAL_G_CONSTRUCTED_REALIZATION_OPEN"
        and pile_receipt["candidate_fiber"]["state"] == "STRUCTURAL_SURVIVOR_WITH_OPEN_REALIZATION"
        and pile_receipt["candidate_fiber"]["survivors"] == ["G_ratio_construendi_forced_v0_1"]
        and len(pile_receipt["candidate_fiber"]["open_by_candidate"]["G_ratio_construendi_forced_v0_1"]) == 12
        and pile_receipt["constituent_intake"]["state"] == "CONSTITUENT_EXACT_COVER_ADMITTED"
        and pile_receipt["constituent_intake"]["count"] == 25
        and pile_receipt["constituent_intake"]["direct_compile_forbidden"]
        and pile_receipt["constituent_intake"]["resident_support_complete"]
        and all(row["structural_state"] == "LOAD_BEARING_PRESSURE" for row in valere_rows)
        and pile_receipt["generation"] >= 1
        and Path(pile_receipt["history_path"]).is_file(),
        {
            "closure": pile_receipt["closure"],
            "candidate_fiber": pile_receipt["candidate_fiber"]["state"],
            "survivors": pile_receipt["candidate_fiber"]["survivors"],
            "open_realization_count": len(
                pile_receipt["candidate_fiber"]["open_by_candidate"].get(
                    "G_ratio_construendi_forced_v0_1",
                    [],
                )
            ),
            "constituent_intake": pile_receipt["constituent_intake"]["state"],
            "constituent_count": pile_receipt["constituent_intake"]["count"],
            "generation": pile_receipt["generation"],
            "history_path": pile_receipt["history_path"],
        },
    )

    forced_candidate = load("hypotheses/G_RATIO_CONSTRUENDI_FORCED_v0_1.json")
    forced_receipt = load("runs/forced_generator_g_v0_1/FORCED_GENERATOR_G_LATEST_v0_1.json")
    forced_component_constraints = {
        constraint_id
        for component in forced_candidate["components"]
        for constraint_id in component["forced_by"]
    }
    forced_hyperedges = {edge["id"] for edge in pile_spec["hyperedges"]}
    forced_perturbation_ids = {
        row["id"] for row in forced_candidate["semantic_perturbations"]
    }
    record(
        "FORCED_GENERATOR_G_CONSTRUCTION",
        forced_candidate["primitive_parent"] == "P_local_cut"
        and forced_candidate["generator_parent"] == "P_self_projection"
        and forced_candidate["action_seat"]["linguistic_vacancy"]["status"]
        == "PROVENANCE_ONLY_ZERO_DERIVATIONAL_FORCE"
        and forced_candidate["action_seat"]["functional"]["status"]
        == "CONSTRAINED_VARIATIONAL_ACTION_SEATED_NATIVE_REDUCTION_OPEN"
        and forced_candidate["invariant_ceiling"]["kind"]
        == "PARTITIONED_INTERNAL_AUDIT_COMPARATOR"
        and "dot(Z)-F_G(Z)" in forced_candidate["action_seat"]["functional"]["construction"]
        and "dot(Pi)=[B,Pi]" in forced_candidate["action_seat"]["functional"]["projector_equation"]
        and "multiplier-free" in forced_candidate["action_seat"]["functional"]["native_reduction"]
        and "Xi_(t+1)" in forced_candidate["invariant_ceiling"]["temporal_unrolling"]
        and "DAG" in forced_candidate["invariant_ceiling"]["acyclicity_rule"]
        and set(forced_candidate["constraint_results"]) == resident_ids
        and forced_component_constraints == resident_ids
        and set(forced_candidate["hyperedge_bindings"]) == forced_hyperedges
        and len(forced_candidate["open_realization_coordinates"]) == 12
        and all(row["broken_constraints"] for row in forced_candidate["component_ablations"])
        and all(
            row["verdict"] == "EXPECTED_CONSTRAINT_FAILURE"
            for row in forced_candidate["semantic_perturbations"]
        )
        and {
            "P_SELF_CERTIFY_ACTIVE_STATE",
            "P_PROMOTE_LINGUISTIC_S",
            "P_VARY_AUDIT_COORDINATES",
            "P_SPLIT_UNIFIED_ACTION",
            "P_SAME_TICK_META_AUDIT",
            "P_ASSUME_VARIATIONAL_INTEGRABILITY",
        }.issubset(forced_perturbation_ids)
        and forced_receipt["status"]
        == "FORCED_GENERATOR_ARCHITECTURE_CONSTRUCTED_PHYSICAL_REALIZATION_OPEN"
        and all(forced_receipt["checks"].values())
        and forced_receipt["parent_compiler_receipt"]["closure"] == "CONSTRUCTION_WITNESS_BOUND",
        {
            "candidate_id": forced_candidate["id"],
            "type_signature": forced_candidate["type_signature"],
            "open_realization_coordinates": forced_candidate["open_realization_coordinates"],
            "receipt_generation": forced_receipt["generation"],
        },
    )

    symbols_registry = load("natural_constants/registry/symbols_v0_1.json")
    symbols = {row["id"]: row for row in symbols_registry["symbols"]}
    beta = symbols["Beta_interface"]["value"]
    omega = symbols["Omega_N"]["value_N2640"]
    rho = symbols["rho_N"]["value_N2640"]
    z0_orbit = symbols["Z0_orbit"]["value"]
    z0_si = symbols["Z0_SI"]["value"]
    k_model = symbols["K_model"]["value_N2640"]
    record("OMEGA_RESIDUE_CLOSURE", close(omega + rho, 1.0), omega + rho)
    record("Z0_ORBIT_EQUATION", close(z0_orbit, 2 * math.pi / beta), z0_orbit)
    record("K_MODEL_EQUATION", close(k_model, omega * z0_orbit), k_model)
    record(
        "Z0_FACE_SEPARATION",
        not close(z0_orbit, z0_si, tolerance=1e-6),
        {"Z0_orbit": z0_orbit, "Z0_SI": z0_si, "gap": z0_orbit - z0_si},
    )

    route_registry = load("natural_constants/registry/route_registry_v0_1.json")
    route_ids = [route["route_id"] for route in route_registry["routes"]]
    forcing_basis = load("natural_constants/registry/forcing_basis_v0_1.json")
    expected_conditions = {
        "K_flow",
        "K_null_image",
        "K_forced_finite",
        "K_unit_morphism",
        "K_provenance",
    }
    record(
        "ABLATION_FORCING_BASIS",
        {row["id"] for row in forcing_basis["conditions"]} == expected_conditions
        and forcing_basis["derived_coordinates"]
        == ["Beta_interface", "Lambda_lane_A", "Zeta_balance"],
        forcing_basis,
    )
    genesis_receipt = load(forcing_basis["construction_receipt"])
    genesis_checks = genesis_receipt["exact_checks"]
    record(
        "PROJECTIVE_GENESIS_DYNAMICS_SPLIT",
        genesis_receipt["status"]
        == "PROJECTIVE_GENESIS_AND_ISOSPECTRAL_DYNAMICS_SEPARATED"
        and genesis_checks["tensor_square_partition"]
        and genesis_checks["k_sweep_is_not_same_orbit_conjugation"]
        and genesis_checks["fixed_k_frame_motion_is_isospectral"]
        and genesis_checks["conjugate_trace_floor"]
        and genesis_checks["beta_is_interface_readout"]
        and genesis_checks["lambda_A_is_lane_readout"]
        and genesis_checks["zeta_is_balance_readout"],
        {
            "status": genesis_receipt["status"],
            "generation": genesis_receipt["generation"],
            "open": genesis_receipt["open"],
        },
    )
    expected_coordinates = {"Beta_interface", "Lambda_lane_A", "Zeta_balance"}
    dependency_failures = [
        route["route_id"]
        for route in route_registry["routes"]
        if route.get("generator_forcing_basis") != forcing_basis["id"]
        or set(route.get("coordinate_dependencies", {})) != expected_coordinates
        or route.get("coordinate_dependencies", {}).get("Beta_interface")
        != "EXPLICIT_ROUTE_STEP"
        or "anchor_incidence" in route
    ]
    record("TYPED_COORDINATE_DEPENDENCIES", not dependency_failures, dependency_failures)

    forbidden_closures = [
        route["route_id"]
        for route in route_registry["routes"]
        if route["witness_independence"] != "INDEPENDENT_EXTERNAL_WITNESS"
        and route["closure_state"] in {"CLAIM_WITNESSED", "CLOSURE_OBTAINED"}
    ]
    record("WITNESS_GATE", not forbidden_closures, forbidden_closures)

    sort_receipt = load("runs/reorganization_v0_1/SORT_2_RECEIPT_v0_1.json")
    sorted_ids = [
        route_id
        for route_class in sort_receipt["same_operation_classes"].values()
        for route_id in route_class
    ]
    sort_exact = sorted(sorted_ids) == sorted(route_ids) and len(sorted_ids) == len(set(sorted_ids))
    record(
        "SORT_2_EXACT_COVER",
        sort_exact,
        {"route_count": len(route_ids), "sorted_count": len(sorted_ids)},
    )

    compare_receipt = load("runs/reorganization_v0_1/COMPARE_RECEIPT_v0_1.json")
    compared_ids = [row["route_id"] for row in compare_receipt["changes"]]
    record(
        "COMPARE_EXACT_COVER",
        sorted(compared_ids) == sorted(route_ids),
        {"route_count": len(route_ids), "compared_count": len(compared_ids)},
    )

    hessian = load("runs/reorganization_v0_1/HESSIAN_REQUESTS_v0_1.json")
    illegal_hessian_promotions = [
        request["id"]
        for request in hessian["requests"]
        if request["state"] in {"CLAIM_WITNESSED", "CLOSURE_OBTAINED"}
    ]
    record("HESSIAN_GATE", not illegal_hessian_promotions, illegal_hessian_promotions)

    perturbation = load("runs/reorganization_v0_1/PERTURBATION_RECEIPT_v0_1.json")
    sensitivities = perturbation["sensitivities"]
    expected_sensitivities = {
        "epsilon": 1 / (8 * math.pi),
        "Z0_orbit": -2 * math.pi / (beta * beta),
        "gJ": 1 / 44,
        "Omega_N": 0.0,
        "K_model": -omega * 2 * math.pi / (beta * beta),
    }
    sensitivity_failures = {
        name: {
            "actual": sensitivities[name],
            "expected": expected,
        }
        for name, expected in expected_sensitivities.items()
        if not close(sensitivities[name], expected, tolerance=1e-6)
    }
    record("BETA_PERTURBATION", not sensitivity_failures, sensitivity_failures)
    record(
        "UNCOMPILED_COORDINATES_CARRIED",
        {row["coordinate"] for row in perturbation["carried"]}
        == {"Lambda_lane_A", "Zeta_balance"},
        perturbation["carried"],
    )

    metrics = load("natural_constants/registry/metric_faces_v0_1.json")
    metric_map = {row["id"]: row for row in metrics["measurements"]}
    record(
        "OBSERVER_SEAT_M4",
        metric_map["m_4"]["readability"] == "CONDITIONAL_SELF_NULL"
        and metric_map["m_4"]["within_stage_readability"]
        == "SELF_VERIFIABLE_IF_CAT_X_CARRIED_OR_JOINT_MAP"
        and metric_map["m_4"]["between_stage_readability"]
        == "READABLE_IF_TRANSITION_EXECUTED_AND_RECEIPTED",
        metric_map["m_4"],
    )

    shell_fermi = load("geometry/shell_fermi_quotient_audit_v0_1.json")
    shell_rejections = {row["id"] for row in shell_fermi["rejected"]}
    record(
        "SHELL_FERMI_QUOTIENT_GATE",
        shell_fermi["status"]
        == "FERMI_QUOTIENT_KMODEL_CANDIDATE_OPEN_KPHYS_REALIZATION_UNSEATED"
        and shell_fermi["prior_gate"]["same_shell_visibility_default"] is True
        and shell_fermi["prior_gate"]["civilization_transfer_mechanism_seated"] is False
        and {
            "civilizations_invisible_at_any_advancement_unconditionally",
            "thetaW_invariance_alone_implies_shell_transport",
        }.issubset(shell_rejections)
        and shell_fermi["K_model_vs_K_phys"]["K_model"]["state"] == "COMPILED_CANDIDATE"
        and shell_fermi["K_model_vs_K_phys"]["K_phys"]["state"] == "UNSEATED_REALIZATION",
        shell_fermi["prior_gate"],
    )
    runtime_bridge = load(
        "runs/runtime_construction_audit_bridge_v0_1/"
        "PIE_V2_RUNTIME_BRIDGE_PROOF_RECEIPT_v0_1.json"
    )
    record(
        "RUNTIME_V07_CAUSAL_PULLBACK",
        runtime_bridge["status"] == "CAUSAL_PULLBACK_INSTANTIATED"
        and not runtime_bridge["failed"]
        and runtime_bridge["checks"]["prior_residue_changes_selection"]
        and runtime_bridge["checks"]["both_lanes_admit_successor"],
        runtime_bridge["checks"],
    )

    world_secant = load(
        "runs/runtime_world_secant_collision_v0_1/"
        "PIE_V2_WORLD_SECANT_COLLISION_PROOF_RECEIPT_v0_1.json"
    )
    record(
        "WORLD_SECANT_COLLISION_EXECUTED",
        world_secant["status"] == "EXECUTED_WORLD_SECANT_COLLISION_INSTANTIATED"
        and not world_secant["failed"]
        and world_secant["checks"]["collision_executed"]
        and world_secant["checks"]["interface_invariant_both_directions"]
        and world_secant["checks"]["physical_hessian_not_overclaimed"],
        world_secant["checks"],
    )

    tamagotchi = load("runtime/tamagotchi/constants_shadow_binding_v0_1.json")
    record(
        "TAMAGOTCHI_V07_LIVE_BOUNDARY",
        tamagotchi["mode"] == "LIVE_V0_7_EXPERIMENT"
        and tamagotchi["mutates_legacy_v0_6_runtime"] is False
        and Path(tamagotchi["carrier"]).is_file()
        and Path(tamagotchi["brain_bridge"]).is_file(),
        {
            "mode": tamagotchi["mode"],
            "mutates_legacy_v0_6_runtime": tamagotchi["mutates_legacy_v0_6_runtime"],
            "carrier": tamagotchi["carrier"],
            "brain_bridge": tamagotchi["brain_bridge"],
        },
    )

    failed = [check for check in checks if check["status"] == "CHECK_FAILED"]
    receipt = {
        "schema": "pie_v2_validation_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "parent": "P_self_projection",
        "status": "VALIDATED_WITH_TYPED_OPEN_RESIDUE" if not failed else "VALIDATION_FAILED",
        "check_count": len(checks),
        "valid_count": len(checks) - len(failed),
        "failed_count": len(failed),
        "checks": checks,
        "open_residue": [
            "independent witnesses absent",
            "m_4 self-null only when selection context is not carried; joint or higher-order recovery remains available",
            "m_5 global realization open; local slope-curvature surrogate seated",
            "Lambda and Zeta perturbation morphisms uncompiled",
            "world-perturbation repeatability, shrinking-amplitude local limit, and continuous physical Hessian dynamics remain open",
        ],
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    output_path = RUN_DIR / "VALIDATION_RECEIPT_v0_1.json"
    output_path.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": receipt["status"],
        "check_count": receipt["check_count"],
        "valid_count": receipt["valid_count"],
        "failed_count": receipt["failed_count"],
        "receipt": str(output_path),
    }, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())





