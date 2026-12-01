from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
COMPILER = PIE_ROOT / "tools" / "compile_ratio_construendi_core_update_package_v0_1.py"
FACTORY = PIE_ROOT / "tools" / "run_ratio_construendi_v0_1.py"
FAILURE = PIE_ROOT / "tools" / "run_failure_reintegrate_v0_1.py"
OPERATOR = PIE_ROOT / "operators" / "pie_main_operator_v1_13.py"
PACKET_JSON = PIE_ROOT / "candidates" / "ratio_construendi_core_update_package_v0_1" / "ratio_construendi_core_update_package_v0_1.json"
CORE_PARENT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE.txt"
CORE_CHILD = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_33_EPOCH_13_RATIO_CONSTRUENDI_CANDIDATE.txt"
OUT_DIR = PIE_ROOT / "runs" / "ratio_construendi_core_update_audit_v0_1"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def input_packet(indicator: str) -> dict[str, Any]:
    return {
        "schema": "pie_residue_packet_v0_1",
        "residue_id": f"rho_audit_{indicator}",
        "source_domain": "core",
        "residue_text": f"audit pressure for {indicator}",
        "forced_roles": ["invariant", "trajectory", "witness", "provenance", "residue"],
        "indicators": {indicator: True},
    }


def main() -> None:
    load_module(COMPILER, "compile_ratio_construendi_core_update_package_v0_1_audit").main()
    packet = load_json(PACKET_JSON)
    operator = load_module(OPERATOR, "pie_main_operator_v1_13_audit").PIEMainOperatorV23
    factory = load_module(FACTORY, "run_ratio_construendi_v0_1_audit")
    failure = load_module(FAILURE, "run_failure_reintegrate_v0_1_ratio_audit")

    route_checks: dict[str, bool] = {}
    for obstruction, action_class in failure.ACTION_CLASS.items():
        receipt = factory.build_receipt(
            input_packet(obstruction),
            primary_obstruction=obstruction,
            action_class=action_class,
        )
        route_checks[obstruction] = bool(
            receipt["closure"] == "CONSTRUCTION_WITNESS_BOUND"
            and receipt["survivor_routes"] == [f"Gamma::{action_class}"]
            and receipt["witness"]["action_class"] == action_class
            and set(receipt["minimal_sufficient_pile"]) == set(operator.construction_constraints)
        )

    sample_failure = failure.build_receipt(input_packet("under_specified"), input_path="INLINE::AUDIT")
    sample_construction = sample_failure["ratio_construendi_receipt"]
    expected_valentia = {
        "conflict_location",
        "conserved_carry",
        "future_affordance",
        "minimal_basis",
        "next_pressure",
        "parent_recovery",
        "readout_after_work",
        "resource_account",
        "state_binding",
    }
    checks = {
        "parent_and_child_exist": CORE_PARENT.exists() and CORE_CHILD.exists(),
        "parent_is_v0_32": packet["prior_core_version"] == "TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE",
        "owner_is_v23": packet["operator_surface"] == "PIEMainOperatorV23",
        "operator_owns_ratio_construendi": "ratio_construendi" in operator.operator_ownership_map(),
        "noether_pressure_is_ancestry_scoped": packet["ancestral_pressures"]["Noether-pressure"]["attribution_scope"].startswith("ancestral pressure"),
        "wolfram_pressure_is_ancestry_scoped": packet["ancestral_pressures"]["Wolfram-pressure"]["attribution_scope"].startswith("ancestral pressure"),
        "every_failure_class_derives_unique_route": all(route_checks.values()),
        "failure_runtime_consumes_bound_witness": sample_failure["next_action_class"] == "operator_refinement",
        "failure_runtime_exports_minimal_pile": set(sample_failure["compiled_next_pressure"]["minimal_sufficient_pile"]) == set(operator.construction_constraints),
        "failure_runtime_exports_valentia": set(sample_failure["compiled_next_pressure"]["valentia"]) == expected_valentia,
        "witness_is_bound_not_described": sample_construction["witness"]["realization_state"] == "BOUND_OPERATIONAL_WITNESS",
        "parent_projection_is_explicit": sample_construction["parent_projection"] == "Pi_parent(K_v0_33)=K_v0_32",
        "downstream_interfaces_untouched": packet["runtime_binding"]["downstream_interfaces_modified"] is False,
    }
    passed = all(checks.values())
    receipt = {
        "schema": "pie_ratio_construendi_core_update_audit_v0_1",
        "checks": checks,
        "route_checks": route_checks,
        "passed": sum(value is True for value in checks.values()),
        "total": len(checks),
        "verdict": "RATIO_CONSTRUENDI_CORE_UPDATE_CANDIDATE_PASS" if passed else "RATIO_CONSTRUENDI_CORE_UPDATE_BLOCKED",
        "direct_read": "typed failures now derive, minimize, compile, and bind one construction witness before action export",
        "valentia": sample_construction["valentia"],
        "carried_residue": packet["carried_residue"],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "ratio_construendi_core_update_audit_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
