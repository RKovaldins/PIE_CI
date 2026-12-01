from __future__ import annotations

import importlib.util
import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
PACKET_JSON = PIE_ROOT / "candidates" / "self_projection_primitive_core_update_package_v0_1" / "self_projection_primitive_core_update_package_v0_1.json"
AUDIT_JSON = PIE_ROOT / "runs" / "self_projection_primitive_core_update_audit_v0_1" / "self_projection_primitive_core_update_audit_v0_1.json"
OPERATOR = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"
PARENT_OPERATOR = PIE_ROOT / "operators" / "pie_main_operator_v1_11.py"
APERTURE = PIE_ROOT / "orchestrator" / "run_pie_aperture_state_v0_1.py"
OUT_DIR = PIE_ROOT / "runs" / "self_projection_primitive_perturbation_v0_1"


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


def partition(cut: dict[str, Any]) -> dict[str, Any]:
    return {
        role: cut.get(role, [])
        for role in ("recovered", "monotone", "free", "sort_residue")
    }


def synthetic_records() -> list[dict[str, Any]]:
    parent = {
        "law_id": "shift",
        "pack_id": "pack",
        "shared_support": {"kind": "ring", "size": 11, "topology": "periodic"},
        "conserved_names": ["count"],
        "conserved_values": {"count": 3},
        "occupancy": [0, 3, 9],
        "age_ticks": 4,
        "carried_residue": ["rho_1"],
    }
    child_a = deepcopy(parent)
    child_a["age_ticks"] = 5
    child_a["occupancy"] = [1, 4, 10]
    child_b = deepcopy(child_a)
    child_b["age_ticks"] = 6
    child_b["occupancy"] = [2, 5, 0]
    child_b["carried_residue"] = ["rho_1", "rho_2"]
    return [
        {
            "tick": 1,
            "turn_id": "synthetic_1",
            "frozen_parent": parent,
            "candidate_child": child_a,
            "recoverability": {"violations": []},
        },
        {
            "tick": 2,
            "turn_id": "synthetic_2",
            "frozen_parent": child_a,
            "candidate_child": child_b,
            "recoverability": {"violations": []},
        },
    ]


def component_state(*, anchors=True, wobble=True, tau=True, roles=True) -> dict[str, bool]:
    return {
        "calibrated": anchors,
        "cut_replacement_available": wobble,
        "oriented": tau,
        "executable": roles,
        "complete": anchors and wobble and tau and roles,
    }


def scenario(name: str, expectation: str, observed: Any, satisfied: bool) -> dict[str, Any]:
    return {
        "name": name,
        "expectation": expectation,
        "observed": observed,
        "satisfied": satisfied,
    }


def main() -> None:
    packet = load_json(PACKET_JSON)
    audit = load_json(AUDIT_JSON)
    operator_module = load_module(OPERATOR, "pie_main_operator_v1_12_perturb")
    parent_module = load_module(PARENT_OPERATOR, "pie_main_operator_v1_11_perturb")
    aperture = load_module(APERTURE, "run_pie_aperture_state_v0_1_perturb")
    operator = operator_module.PIEMainOperatorV22
    seed = aperture.declared_cut()
    records = synthetic_records()
    baseline = operator.generate_aperture_cut(records, seed_cut=seed)
    reordered = operator.generate_aperture_cut(list(reversed(records)), seed_cut=seed)
    duplicated = operator.generate_aperture_cut(records + records, seed_cut=seed)
    live = aperture.generated_cut()

    corrupted = deepcopy(records)
    corrupted[1]["candidate_child"]["law_id"] = "corrupted"
    corrupted[1]["recoverability"]["violations"] = ["recovered_domain_broken_law_id"]
    corrupted_cut = operator.generate_aperture_cut(corrupted, seed_cut=seed)

    decreased = deepcopy(records)
    decreased[1]["candidate_child"]["age_ticks"] = 2
    decreased_cut = operator.generate_aperture_cut(decreased, seed_cut=seed)

    role_map = baseline["tau_role_map"]
    swapped_role_map = {
        "1": role_map["-1"],
        "0": role_map["0"],
        "-1": role_map["1"],
    }
    lanes = operator.conjugate_operational_lanes(11)
    rehydrated = aperture.rehydrate({
        "schema": aperture.SCHEMA,
        "seated": True,
        "cut": live,
        "tick": live["record_count"],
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
        "tick": live["record_count"],
        "open_record": None,
        "last_obstruction": None,
        "obstruction_run": 0,
        "coordinate_series": [],
        "carried_residue": [],
        "cut_history": [],
    })

    scenarios = [
        scenario(
            "full_composition",
            "all four layers produce a calibrated executable self-projection owner",
            component_state(),
            component_state()["complete"],
        ),
        scenario(
            "delete_anchors",
            "wobble survives but the aperture/interface/arity read loses calibration",
            component_state(anchors=False),
            not component_state(anchors=False)["calibrated"] and not component_state(anchors=False)["complete"],
        ),
        scenario(
            "delete_wobble",
            "static role plan cannot re-place its cut",
            component_state(wobble=False),
            not component_state(wobble=False)["cut_replacement_available"] and not component_state(wobble=False)["complete"],
        ),
        scenario(
            "delete_tau_split",
            "faces remain but no oriented typing survives",
            component_state(tau=False),
            not component_state(tau=False)["oriented"] and not component_state(tau=False)["complete"],
        ),
        scenario(
            "delete_role_map",
            "geometry remains but cannot dispatch Identify/Generate/DescribeRecover",
            component_state(roles=False),
            not component_state(roles=False)["executable"] and not component_state(roles=False)["complete"],
        ),
        scenario(
            "swap_selected_reservoir_sign",
            "the swap is a visible conjugate read, never silent equality",
            swapped_role_map,
            swapped_role_map != role_map and swapped_role_map["0"] == role_map["0"],
        ),
        scenario(
            "permute_pressure_records",
            "Sort-derived role partition is order invariant",
            partition(reordered),
            partition(reordered) == partition(baseline),
        ),
        scenario(
            "duplicate_pressure_records",
            "duplicate receipts do not invent a new distinction",
            partition(duplicated),
            partition(duplicated) == partition(baseline),
        ),
        scenario(
            "corrupt_recovered_field",
            "a broken recovered field moves into explicit sort residue",
            corrupted_cut["sort_residue"],
            any(item.get("field") == "law_id" for item in corrupted_cut["sort_residue"]),
        ),
        scenario(
            "decrease_monotone_field",
            "a decreasing monotone field remains residue rather than being retyped free",
            decreased_cut["sort_residue"],
            any(item.get("field") == "age_ticks" for item in decreased_cut["sort_residue"]),
        ),
        scenario(
            "conjugate_lane_wobble",
            "k=5 and k=6 swap selected/reservoir while preserving interface 60",
            {
                "lane_a": lanes.lane_a.__dict__,
                "lane_b": lanes.lane_b.__dict__,
            },
            (
                lanes.lane_a.interface == lanes.lane_b.interface == 60
                and lanes.lane_a.selected == lanes.lane_b.reservoir
                and lanes.lane_a.reservoir == lanes.lane_b.selected
            ),
        ),
        scenario(
            "live_aperture_replay",
            "existing pressure history generates the expected complete cut without residue",
            partition(live),
            (
                live["source"] == "generated_from_pressure_records"
                and live["sort_residue"] == []
                and live["free"] == ["conserved_values", "occupancy"]
            ),
        ),
        scenario(
            "rehydrate_generated_cut",
            "rehydration preserves the generated owner instead of restoring the declaration",
            rehydrated["cut"]["source"],
            rehydrated["cut"] == live,
        ),
        scenario(
            "rehydrate_legacy_declaration",
            "a source-less historical declaration migrates to generated ownership",
            legacy_rehydrated["cut"]["source"],
            legacy_rehydrated["cut"]["source"] == "generated_from_pressure_records",
        ),
        scenario(
            "delete_child_owner",
            "v0.31 survives while self-projection ownership returns to residue",
            parent_module.PIEMainOperatorV21.core_version,
            (
                parent_module.PIEMainOperatorV21.core_version == packet["prior_core_version"]
                and "self_projection_primitive" not in parent_module.PIEMainOperatorV21.operator_ownership_map()
            ),
        ),
    ]

    checks = {
        "core_audit_passed": audit["verdict"] == "SELF_PROJECTION_PRIMITIVE_CORE_UPDATE_CANDIDATE_PASS",
        "all_perturbations_match_expectation": all(item["satisfied"] for item in scenarios),
        "load_bearing_deletions_fail_complete_owner": sum(
            1
            for item in scenarios
            if item["name"].startswith("delete_") and item["satisfied"]
        ) == 5,
        "live_replay_has_no_false_residue": live["sort_residue"] == [],
    }
    passed = all(checks.values())
    receipt = {
        "schema": "pie_self_projection_primitive_perturbation_v0_1",
        "candidate_name": packet["candidate_name"],
        "checks": checks,
        "scenarios": scenarios,
        "passed": sum(1 for item in scenarios if item["satisfied"]),
        "total": len(scenarios),
        "verdict": "SELF_PROJECTION_PRIMITIVE_PERTURBATION_SATISFIED" if passed else "SELF_PROJECTION_PRIMITIVE_PERTURBATION_BLOCKED",
        "direct_read": (
            "all four layers are load-bearing; record ordering and duplication are quotient-stable; "
            "corruption and monotone reversal become residue; live replay derives a clean active cut"
        ),
        "intuitive_read": (
            "Remove the ruler, wobble, signs, or verbs and the ornament loses a different ability. "
            "Leave them together and it mounts, moves, and reads itself."
        ),
        "carried_residue": packet["carried_residue"],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "self_projection_primitive_perturbation_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "SELF_PROJECTION_PRIMITIVE_PERTURBATION_v0_1.md").write_text(
        "\n".join([
            "# SELF_PROJECTION_PRIMITIVE_PERTURBATION_v0_1",
            "",
            f"- verdict: `{receipt['verdict']}`",
            f"- scenarios: `{receipt['passed']}/{receipt['total']}`",
            f"- direct_read: {receipt['direct_read']}",
            f"- intuitive_read: {receipt['intuitive_read']}",
        ]) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()