from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


V2_ROOT = Path(__file__).resolve().parents[1]
GEOMETRY_PATH = V2_ROOT / "geometry" / "backward_symbolic_synthesis_v0_1.json"
RESIDUE_REGISTRY_PATH = V2_ROOT / "natural_constants" / "residues" / "residue_registry_v0_1.json"

MOTION_BY_DIAGNOSTIC = {
    "MISSING": "GenerateSeparator",
    "ADD": "GenerateSeparator",
    "UNDER_SPECIFIED": "SortIdentify",
    "REFINE": "SortIdentify",
    "MISBOUND": "PullbackInstantiate",
    "REBIND": "PullbackInstantiate",
}

ACTION_BY_MODE_AND_MOTION = {
    ("constants", "GenerateSeparator"): "stress_route",
    ("constants", "SortIdentify"): "compare_routes",
    ("constants", "PullbackInstantiate"): "run_route",
    ("circuit", "GenerateSeparator"): "find_critical_wires",
    ("circuit", "SortIdentify"): "run_board",
    ("circuit", "PullbackInstantiate"): "run_board",
    ("world", "PullbackInstantiate"): "apply_carried_residue",
}

ACTION_COST = {
    "compare_routes": 1,
    "find_critical_wires": 1,
    "run_board": 2,
    "run_route": 2,
    "apply_carried_residue": 2,
    "stress_route": 3,
}


WORLD_TRIAD_AXES = ("closure", "carriedResidue", "wound")
WORLD_PERTURBATION_DIRECTIONS = {"wound_world": 1, "heal_world": -1}

def canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def payload_hash(payload: Any) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def residue_key(residue: Mapping[str, Any]) -> str:
    identity = {
        "field_id": residue.get("field_id"),
        "diagnostic_class": residue.get("diagnostic_class"),
        "disposition": residue.get("disposition"),
        "translation_residue": residue.get("translation_residue"),
    }
    return f"rho_{payload_hash(identity)[:16]}"


def action_key(action: Mapping[str, Any]) -> str:
    material = {
        key: value
        for key, value in action.items()
        if key not in {"reason", "pie_v2_origin", "source_residue_keys", "operator_motion"}
    }
    return canonical_json(material)


def effective_mode(snapshot: Mapping[str, Any], explicit_actions: Sequence[Mapping[str, Any]]) -> str:
    for action in explicit_actions:
        if action.get("type") == "set_mode" and action.get("mode") in {"world", "circuit", "constants"}:
            return str(action["mode"])
    mode = str(snapshot.get("mode") or "world")
    return mode if mode in {"world", "circuit", "constants"} else "world"


def operator_motion(residue: Mapping[str, Any]) -> str | None:
    for key in ("diagnostic_class", "disposition"):
        value = str(residue.get(key) or "").upper()
        if value in MOTION_BY_DIAGNOSTIC:
            return MOTION_BY_DIAGNOSTIC[value]
    if residue.get("translation_residue"):
        return "GenerateSeparator"
    return None


def lane_response(lane: Mapping[str, Any], motion: str) -> float:
    if motion == "GenerateSeparator":
        return float(lane.get("interface") or 0.0)
    if motion == "SortIdentify":
        return float(lane.get("selected") or 0.0)
    if motion == "PullbackInstantiate":
        return float(lane.get("reservoir") or 0.0)
    return 0.0


def world_metric_triplet(snapshot: Mapping[str, Any]) -> dict[str, float]:
    metrics = dict((snapshot.get("world") or {}).get("metrics") or {})
    return {axis: float(metrics.get(axis) or 0.0) for axis in WORLD_TRIAD_AXES}


def compile_executed_world_perturbation(
    *,
    world_before: Mapping[str, Any],
    world_after: Mapping[str, Any],
    action_plan: Sequence[Mapping[str, Any]],
    action_reads: Sequence[str],
    lane_binding: Mapping[str, Any],
    step_id: str,
) -> dict[str, Any]:
    action_types = [str(row.get("type") or "") for row in action_plan]
    perturbations = [name for name in action_types if name in WORLD_PERTURBATION_DIRECTIONS]
    base = {
        "schema": "pie_v2_executed_world_perturbation_v0_1",
        "step_id": step_id,
        "declared_observable": "world_tri_face=(closure,carriedResidue,wound)",
        "projection_law": "R_lane(deltaW)=(SEL*dclosure+INT*dcarry+RES*dwound)/N^2",
        "scope": "EXECUTED_WORLD_TRANSITION_LANE_READOUT",
        "action_types": action_types,
        "action_reads": list(action_reads),
        "valid": False,
    }
    if not perturbations:
        return {**base, "status": "NO_DECLARED_WORLD_PERTURBATION"}
    if len(perturbations) != 1:
        return {**base, "status": "AMBIGUOUS_WORLD_PERTURBATION", "perturbations": perturbations}

    action_type = perturbations[0]
    direction = WORLD_PERTURBATION_DIRECTIONS[action_type]
    before_mode = str(world_before.get("mode") or "world")
    after_mode = str(world_after.get("mode") or "world")
    before_world = dict(world_before.get("world") or {})
    after_world = dict(world_after.get("world") or {})
    before_preset = str(before_world.get("preset_id") or "")
    after_preset = str(after_world.get("preset_id") or "")
    before = world_metric_triplet(world_before)
    after = world_metric_triplet(world_after)
    delta = {axis: after[axis] - before[axis] for axis in WORLD_TRIAD_AXES}
    amplitude = delta["wound"]

    if before_mode != "world" or after_mode != "world":
        return {**base, "status": "WORLD_MODE_NOT_PRESERVED", "action_type": action_type}
    if not before_preset or before_preset != after_preset:
        return {
            **base,
            "status": "WORLD_CARRIER_NOT_PRESERVED",
            "action_type": action_type,
            "preset_before": before_preset,
            "preset_after": after_preset,
        }
    if abs(amplitude) <= 1e-12:
        return {**base, "status": "PERTURBATION_AMPLITUDE_NULL", "action_type": action_type, "delta": delta}
    if amplitude * direction <= 0.0:
        return {
            **base,
            "status": "PERTURBATION_DIRECTION_MISMATCH",
            "action_type": action_type,
            "expected_direction": direction,
            "observed_amplitude": amplitude,
            "delta": delta,
        }

    carrier = int(lane_binding.get("carrier") or 0)
    normalization = float(carrier * carrier or 1)

    def project(lane: Mapping[str, Any]) -> dict[str, float]:
        selected = float(lane.get("selected") or 0.0)
        interface = float(lane.get("interface") or 0.0)
        reservoir = float(lane.get("reservoir") or 0.0)
        selected_delta = selected * delta["closure"] / normalization
        interface_delta = interface * delta["carriedResidue"] / normalization
        reservoir_delta = reservoir * delta["wound"] / normalization
        response_delta = selected_delta + interface_delta + reservoir_delta
        return {
            "selected_delta": selected_delta,
            "interface_delta": interface_delta,
            "reservoir_delta": reservoir_delta,
            "response_delta": response_delta,
            "response_per_wound": response_delta / amplitude,
            "interface_per_wound": interface_delta / amplitude,
        }

    lane_a = project(dict(lane_binding.get("lane_a") or {}))
    lane_b = project(dict(lane_binding.get("lane_b") or {}))
    return {
        **base,
        "status": "EXECUTED_WORLD_PERTURBATION_WITNESSED",
        "valid": True,
        "perturbation_family": "world_wound_axis_v0_1",
        "action_type": action_type,
        "direction": direction,
        "preset_id": before_preset,
        "world_before_hash": payload_hash(world_before),
        "world_after_hash": payload_hash(world_after),
        "metrics_before": before,
        "metrics_after": after,
        "delta": delta,
        "amplitude": amplitude,
        "normalization": normalization,
        "lane_a": lane_a,
        "lane_b": lane_b,
        "invariant_interface_equal": abs(lane_a["interface_delta"] - lane_b["interface_delta"]) <= 1e-12,
        "oriented_response_gap": lane_b["response_delta"] - lane_a["response_delta"],
    }


def collide_executed_world_perturbations(perturbations: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    valid = [dict(row) for row in perturbations if row.get("valid")]
    latest: dict[int, dict[str, Any]] = {}
    for row in valid:
        latest[int(row.get("direction") or 0)] = row
    base = {
        "schema": "pie_v2_executed_world_secant_collision_v0_1",
        "declared_observable": "world_tri_face=(closure,carriedResidue,wound)",
        "scope": "EXECUTED_BIDIRECTIONAL_SECANT_NOT_CONTINUOUS_PHYSICAL_HESSIAN",
        "physical_hessian_status": "OPEN_REPEATABILITY_AND_LOCAL_LIMIT_REQUIRED",
    }
    missing = [direction for direction in (-1, 1) if direction not in latest]
    if missing:
        return {
            **base,
            "status": "PENDING_OPPOSITE_WORLD_PERTURBATION",
            "missing_directions": missing,
            "witnessed_directions": sorted(latest),
        }

    minus = latest[-1]
    plus = latest[1]
    compatible = (
        minus.get("perturbation_family") == plus.get("perturbation_family")
        and minus.get("preset_id") == plus.get("preset_id")
        and minus.get("declared_observable") == plus.get("declared_observable")
    )
    if not compatible:
        return {
            **base,
            "status": "PERTURBATION_CHART_MISMATCH",
            "minus_step": minus.get("step_id"),
            "plus_step": plus.get("step_id"),
        }

    amplitude_span = abs(float(plus["amplitude"])) + abs(float(minus["amplitude"]))
    if amplitude_span <= 1e-12:
        return {**base, "status": "PERTURBATION_SPAN_NULL"}

    def secant(lane_id: str) -> float:
        plus_slope = float((plus.get(lane_id) or {}).get("response_per_wound") or 0.0)
        minus_slope = float((minus.get(lane_id) or {}).get("response_per_wound") or 0.0)
        return 2.0 * (plus_slope - minus_slope) / amplitude_span

    lane_a_curvature = secant("lane_a")
    lane_b_curvature = secant("lane_b")
    gap = lane_b_curvature - lane_a_curvature
    return {
        **base,
        "status": "EXECUTED_BIDIRECTIONAL_SECANT_COLLISION",
        "perturbation_family": plus.get("perturbation_family"),
        "preset_id": plus.get("preset_id"),
        "minus_step": minus.get("step_id"),
        "plus_step": plus.get("step_id"),
        "amplitude_span": amplitude_span,
        "lane_a_secant_curvature": lane_a_curvature,
        "lane_b_secant_curvature": lane_b_curvature,
        "curvature_gap_b_minus_a": gap,
        "second_order_equal": abs(gap) <= 1e-12,
        "classification": "MATCHED_WORLD_SECANT_SAME_SAME" if abs(gap) <= 1e-12 else "MATCHED_WORLD_SECANT_DISTINCT_CURVATURE",
        "invariant_interface_preserved": bool(plus.get("invariant_interface_equal") and minus.get("invariant_interface_equal")),
        "ancestry": [minus.get("step_id"), plus.get("step_id")],
    }

def merge_action(actions: list[dict[str, Any]], successor: Mapping[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    merged = [dict(action) for action in actions]
    successor_key = action_key(successor)
    for index, action in enumerate(merged):
        if action_key(action) != successor_key:
            continue
        existing_sources = list(action.get("source_residue_keys") or [])
        for source in successor.get("source_residue_keys") or []:
            if source not in existing_sources:
                existing_sources.append(source)
        action.update({
            "pie_v2_origin": successor.get("pie_v2_origin"),
            "operator_motion": successor.get("operator_motion"),
            "source_residue_keys": existing_sources,
        })
        merged[index] = action
        return merged, False
    merged.append(dict(successor))
    return merged, True


def compile_runtime_successor(
    *,
    explicit_actions: Sequence[Mapping[str, Any]],
    snapshot: Mapping[str, Any],
    current_residue: Sequence[Mapping[str, Any]],
    prior_residue: Sequence[Mapping[str, Any]],
    lane_binding: Mapping[str, Any],
) -> dict[str, Any]:
    geometry = read_json(GEOMETRY_PATH)
    registry = read_json(RESIDUE_REGISTRY_PATH)
    actions = [dict(action) for action in explicit_actions]
    mode = effective_mode(snapshot, actions)
    lane_a = dict(lane_binding.get("lane_a") or {})
    lane_b = dict(lane_binding.get("lane_b") or {})
    denominator = float(geometry.get("symbols", {}).get("D_A") or 1.0)

    candidates_by_key: dict[str, dict[str, Any]] = {}
    for source, rows, source_priority in (
        ("current", current_residue, 2),
        ("prior", prior_residue, 1),
    ):
        for row in rows:
            residue = dict(row)
            key = str(residue.get("residue_key") or residue_key(residue))
            motion = operator_motion(residue)
            action_type = ACTION_BY_MODE_AND_MOTION.get((mode, motion or ""))
            if not motion or not action_type:
                continue
            candidate_id = f"{motion}:{action_type}"
            candidate = candidates_by_key.setdefault(candidate_id, {
                "candidate_id": candidate_id,
                "motion": motion,
                "action": {
                    "type": action_type,
                    "reason": f"PIE v2 {motion} pulled through {mode} from typed residue",
                    "pie_v2_origin": "PullbackInstantiate",
                    "operator_motion": motion,
                    "source_residue_keys": [],
                },
                "source_residue_keys": [],
                "source_kinds": [],
                "priority": source_priority,
                "cost": ACTION_COST[action_type],
            })
            if key not in candidate["source_residue_keys"]:
                candidate["source_residue_keys"].append(key)
                candidate["action"]["source_residue_keys"].append(key)
            if source not in candidate["source_kinds"]:
                candidate["source_kinds"].append(source)
            candidate["priority"] = max(candidate["priority"], source_priority)

    candidates = list(candidates_by_key.values())
    for candidate in candidates:
        response_a = lane_response(lane_a, candidate["motion"])
        response_b = lane_response(lane_b, candidate["motion"])
        candidate["matched_second_order_response"] = {
            "lane_a": response_a / denominator,
            "lane_b": response_b / denominator,
            "contrast": (response_b - response_a) / denominator,
            "normalization": denominator,
            "scope": "ACTION_SELECTION_CHART_NOT_WORLD_DYNAMICS",
        }
        candidate["lane_a_score"] = (
            candidate["priority"] * 1000.0
            - candidate["cost"] * 0.01
            - response_a / denominator
        )
        candidate["lane_b_score"] = (
            candidate["priority"] * 1000.0
            - candidate["cost"] * 0.01
            + response_b / denominator
        )

    lane_a_selected = max(candidates, key=lambda row: (row["lane_a_score"], row["candidate_id"]), default=None)
    lane_b_selected = max(candidates, key=lambda row: (row["lane_b_score"], row["candidate_id"]), default=None)
    same_successor = bool(
        lane_a_selected
        and lane_b_selected
        and lane_a_selected["candidate_id"] == lane_b_selected["candidate_id"]
    )

    if not candidates:
        collision_status = "NO_PULLBACK_CANDIDATE"
    elif same_successor:
        collision_status = "HESSIAN_COMPARE_ADMITTED"
    else:
        collision_status = "HESSIAN_COLLISION_OPEN"

    successor = dict(lane_a_selected["action"]) if same_successor and lane_a_selected else None
    successor_added = False
    if successor:
        actions, successor_added = merge_action(actions, successor)

    baseline_keys = [action_key(action) for action in explicit_actions]
    final_keys = [action_key(action) for action in actions]
    prior_keys = {
        str(row.get("residue_key") or residue_key(row))
        for row in prior_residue
    }
    selected_sources = set(successor.get("source_residue_keys") or []) if successor else set()
    prior_changed_selection = bool(prior_keys & selected_sources and baseline_keys != final_keys)

    return {
        "schema": "pie_v2_runtime_construction_audit_bridge_v0_1",
        "status": (
            "PULLBACK_INSTANTIATED_ACTIVE"
            if prior_changed_selection
            else "CURRENT_RESIDUE_STEERING_ACTIVE"
            if successor and baseline_keys != final_keys
            else collision_status
        ),
        "operator_cycle": ["GenerateSeparator", "SortIdentify", "PullbackInstantiate"],
        "mode": mode,
        "provenance": {
            "geometry_path": str(GEOMETRY_PATH),
            "geometry_hash": payload_hash(geometry),
            "residue_registry_path": str(RESIDUE_REGISTRY_PATH),
            "residue_registry_hash": payload_hash(registry),
            "lane_binding_hash": payload_hash(lane_binding),
        },
        "declared_observable": {
            "current_residue_keys": [str(row.get("residue_key") or residue_key(row)) for row in current_residue],
            "prior_residue_keys": sorted(prior_keys),
            "readout": "change in executable surface action support",
        },
        "candidates": candidates,
        "lane_a": {
            "policy": "minimal lawful return",
            "selected_candidate_id": lane_a_selected["candidate_id"] if lane_a_selected else None,
        },
        "lane_b": {
            "policy": "maximum admitted interface response",
            "selected_candidate_id": lane_b_selected["candidate_id"] if lane_b_selected else None,
        },
        "collision": {
            "status": collision_status,
            "same_successor": same_successor,
            "selected_candidate_id": lane_a_selected["candidate_id"] if same_successor and lane_a_selected else None,
            "world_hessian_status": "PENDING_EXECUTED_MATCHED_PERTURBATIONS",
        },
        "pullback": {
            "successor": successor,
            "successor_added": successor_added,
            "source_residue_keys": sorted(selected_sources),
            "prior_residue_changed_selection": prior_changed_selection,
        },
        "bounded_active_influence": {
            "baseline_action_keys": baseline_keys,
            "influenced_action_keys": final_keys,
            "selection_changed": baseline_keys != final_keys,
            "prior_residue_causal": prior_changed_selection,
        },
        "actions": actions,
    }


def main() -> int:
    print(json.dumps({
        "schema": "pie_v2_runtime_construction_audit_bridge_cli_v0_1",
        "status": "CALLABLE_LIBRARY_READY",
        "geometry": str(GEOMETRY_PATH),
        "residue_registry": str(RESIDUE_REGISTRY_PATH),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

