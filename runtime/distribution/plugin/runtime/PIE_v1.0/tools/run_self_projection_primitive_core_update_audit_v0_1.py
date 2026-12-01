from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
COMPILER = PIE_ROOT / "tools" / "compile_self_projection_primitive_core_update_package_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "self_projection_primitive_core_update_package_v0_1" / "self_projection_primitive_core_update_package_v0_1.json"
CORE_PARENT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_31_EPOCH_13_CONJUGATE_OPERATIONAL_LANES_CANDIDATE.txt"
CORE_CHILD = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE.txt"
OPERATOR = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"
APERTURE = PIE_ROOT / "orchestrator" / "run_pie_aperture_state_v0_1.py"
OUT_DIR = PIE_ROOT / "runs" / "self_projection_primitive_core_update_audit_v0_1"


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


def sample_state() -> dict[str, Any]:
    return {
        "law_id": "shift",
        "pack_id": "pack",
        "shared_support": {"kind": "ring", "size": 11, "topology": "periodic"},
        "conserved_names": ["count"],
        "conserved_values": {"count": 3},
        "occupancy": [0, 3, 9],
        "age_ticks": 4,
        "carried_residue": ["rho_1"],
    }


def main() -> None:
    load_module(COMPILER, "compile_self_projection_primitive_core_update_package_v0_1_audit").main()
    packet = load_json(PACKET_JSON)
    operator_module = load_module(OPERATOR, "pie_main_operator_v1_12_audit")
    aperture = load_module(APERTURE, "run_pie_aperture_state_v0_1_audit")
    operator = operator_module.PIEMainOperatorV22
    primitive = operator.self_projection_primitive(11)
    cut = aperture.generated_cut()
    parent = sample_state()

    free_child = dict(parent)
    free_child["occupancy"] = [1, 4, 10]
    free_check = aperture.recoverability(parent, free_child, cut)

    recovered_break = dict(parent)
    recovered_break["law_id"] = "other"
    recovered_break_check = aperture.recoverability(parent, recovered_break, cut)

    monotone_break = dict(parent)
    monotone_break["age_ticks"] = 3
    monotone_break_check = aperture.recoverability(parent, monotone_break, cut)

    rehydrated = aperture.rehydrate({
        "schema": aperture.SCHEMA,
        "seated": True,
        "cut": cut,
        "tick": 139,
        "open_record": None,
        "last_obstruction": None,
        "obstruction_run": 0,
        "coordinate_series": [],
        "carried_residue": [],
        "cut_history": [],
    })
    legacy_cut = aperture.declared_cut()
    legacy_cut.pop("source", None)
    legacy_rehydrated = aperture.rehydrate({
        "schema": aperture.SCHEMA,
        "seated": True,
        "cut": legacy_cut,
        "tick": 139,
        "open_record": None,
        "last_obstruction": None,
        "obstruction_run": 0,
        "coordinate_series": [],
        "carried_residue": [],
        "cut_history": [],
    })
    role_map = cut["tau_role_map"]
    all_fields = cut["recovered"] + cut["monotone"] + cut["free"]
    expected_roles = {
        "recovered": ["conserved_names", "law_id", "pack_id", "shared_support"],
        "monotone": ["age_ticks", "carried_residue"],
        "free": ["conserved_values", "occupancy"],
    }
    checks = {
        "frozen_parent_is_v0_31": packet["prior_core_version"] == "TYPED_OPERATOR_RING_v0_31_EPOCH_13_CONJUGATE_OPERATIONAL_LANES_CANDIDATE",
        "parent_and_child_exist": CORE_PARENT.exists() and CORE_CHILD.exists(),
        "operator_owner_is_v22": packet["operator_surface"] == "PIEMainOperatorV22",
        "primitive_parent_is_local_cut": operator.operator_ownership_map()["self_projection_primitive"]["primitive_parent"] == "P_local_cut",
        "anchors_exact": (
            abs(primitive.anchors[0] - 11 / 4) < 1e-15
            and abs(primitive.anchors[1] - 1 / 60) < 1e-15
            and abs(primitive.anchors[2] - math.sqrt(2)) < 1e-15
        ),
        "signed_faces_exact": set(role_map) == {"1", "0", "-1"},
        "role_map_exact": (
            role_map["1"]["operator"] == "Identify"
            and role_map["0"]["operator"] == "Generate"
            and role_map["-1"]["operator"] == "DescribeRecover"
        ),
        "owner_coordinates_exact": list(primitive.owner_coordinates) == ["place_cut", "recover_basis", "evaluate_read"],
        "conjugate_interface_realizes_wobble": (
            operator.conjugate_operational_lanes(11).lane_a.interface
            == operator.conjugate_operational_lanes(11).lane_b.interface
            == 60
        ),
        "live_cut_is_generated": cut["source"] == "generated_from_pressure_records",
        "live_cut_has_pressure_evidence": cut["record_count"] >= 1,
        "recovered_partition_exact": cut["recovered"] == expected_roles["recovered"],
        "monotone_partition_exact": cut["monotone"] == expected_roles["monotone"],
        "free_partition_exact": cut["free"] == expected_roles["free"],
        "no_false_sort_residue": cut["sort_residue"] == [],
        "partition_has_no_duplicate_fields": len(all_fields) == len(set(all_fields)),
        "free_motion_is_admitted": free_check["holds"],
        "recovered_break_is_detected": not recovered_break_check["holds"] and "recovered_domain_broken_law_id" in recovered_break_check["violations"],
        "monotone_break_is_detected": not monotone_break_check["holds"] and "monotone_domain_broken_age_ticks" in monotone_break_check["violations"],
        "rehydrate_preserves_generated_owner": rehydrated["cut"] == cut,
        "rehydrate_migrates_legacy_declaration": legacy_rehydrated["cut"]["source"] == "generated_from_pressure_records",
        "project_consumes_generated_cut": set(aperture.project(parent, cut)) == set(cut["recovered"]),
        "parent_recovery_declared": packet["recovery"]["parent_projection"] == "Pi_parent(K_v0_32)=K_v0_31",
    }
    passed = all(checks.values())
    receipt = {
        "schema": "pie_self_projection_primitive_core_update_audit_v0_1",
        "checks": checks,
        "passed": sum(1 for value in checks.values() if value),
        "total": len(checks),
        "live_cut": {
            key: cut[key]
            for key in ("source", "record_count", "recovered", "monotone", "free", "sort_residue", "tau_role_map", "anchors")
        },
        "verdict": "SELF_PROJECTION_PRIMITIVE_CORE_UPDATE_CANDIDATE_PASS" if passed else "SELF_PROJECTION_PRIMITIVE_CORE_UPDATE_BLOCKED",
        "direct_read": (
            "the v0.31 conjugate interface, signed triad, and anchor grading now own a pressure-generated "
            "aperture with place-cut, recover-basis, and evaluate-read coordinates"
        ),
        "intuitive_read": (
            "The ornament now carries its own mounting socket: it can place the axis, learn which parts stay fixed, "
            "and read the wobble without the desk silently choosing for it."
        ),
        "carried_residue": packet["carried_residue"],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "self_projection_primitive_core_update_audit_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "SELF_PROJECTION_PRIMITIVE_CORE_UPDATE_AUDIT_v0_1.md").write_text(
        "\n".join([
            "# SELF_PROJECTION_PRIMITIVE_CORE_UPDATE_AUDIT_v0_1",
            "",
            "\\[",
            "P_{\\rm self-projection}=[\\Phi_{\\rm ID/G/D}\\circ\\tau_{\\rm split}\\circ\\mathcal W_{\\Lambda,\\beta,\\zeta}]_{\\sim_I}",
            "\\]",
            "",
            f"- verdict: `{receipt['verdict']}`",
            f"- checks: `{receipt['passed']}/{receipt['total']}`",
            f"- direct_read: {receipt['direct_read']}",
            f"- intuitive_read: {receipt['intuitive_read']}",
        ]) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()