from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
LANE_B_PLANNER_PATH = (
    PIE_ROOT
    / "EPOCH 13"
    / "lanes"
    / "lane_b_interactive_derivation_v0_1"
    / "runner"
    / "lane_b_orchestration_planner_operator_v0_1.py"
)
CONSTANTS_IMPORT_PATH = (
    PIE_ROOT
    / "CABBAGE UNIVERSE"
    / "tamagotchi"
    / "exports"
    / "constants_layer_import_v0_1"
    / "constants_layer_import_v0_1.json"
)


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


PLANNER = load_module(LANE_B_PLANNER_PATH, "pie_live_lane_b_shadow_planner_v0_1")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def canonical_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def runtime_telemetry(snapshot: dict[str, Any]) -> dict[str, Any]:
    telemetry = (snapshot.get("constants") or {}).get("telemetry") or {}
    return telemetry if isinstance(telemetry, dict) else {}


def telemetry_binding(
    telemetry: dict[str, Any],
    *,
    constant_id: str,
    route_id: str,
) -> dict[str, Any]:
    if not telemetry:
        return {
            "status": "NO_RUNTIME_TELEMETRY",
            "binding_valid": False,
            "checks": {},
        }
    checks = {
        "receipt_schema_present": bool(telemetry.get("schema")),
        "event_id_present": bool(telemetry.get("event_id")),
        "constant_matches": telemetry.get("constant_id") == constant_id,
        "route_matches": telemetry.get("route_id") == route_id,
        "closure_class_present": bool(telemetry.get("closure_status")),
        "provenance_present": bool(telemetry.get("provenance")),
        "route_states_present": bool(telemetry.get("route_states")),
    }
    identity_matches = checks["constant_matches"] and checks["route_matches"]
    binding_valid = identity_matches and all(checks.values())
    return {
        "status": (
            "RUNTIME_WITNESS_BOUND"
            if binding_valid
            else "TELEMETRY_FOR_OTHER_SELECTOR"
            if not identity_matches
            else "RUNTIME_WITNESS_INCOMPLETE"
        ),
        "binding_valid": binding_valid,
        "checks": checks,
        "event_id": telemetry.get("event_id"),
        "constant_id": telemetry.get("constant_id"),
        "route_id": telemetry.get("route_id"),
        "closure_status": telemetry.get("closure_status"),
        "raw_value": telemetry.get("raw_value"),
        "normalized_value": telemetry.get("normalized_value"),
        "residual": telemetry.get("residual"),
        "residue": list(telemetry.get("residue") or []),
    }


def build_constants_boundary_interface(snapshot: dict[str, Any]) -> dict[str, Any]:
    constants = read_json(CONSTANTS_IMPORT_PATH)
    omega_seat = constants["epoch6_normalization_seat"]["omega_seat"]
    omega = omega_seat["empirical"]["Omega_empirical"]
    rho = omega_seat["empirical"]["rho_empirical"]
    spine = constants["archived_normalization_spine"]
    quarter_left = spine["Z0_read"]["value"] * spine["epsilon"]["value"]
    quarter_right = spine["Lambda"]["value"] / 11.0
    audit = constants["current_constants_audit"]
    telemetry = runtime_telemetry(snapshot)
    alpha_binding = telemetry_binding(
        telemetry,
        constant_id="alpha_inv",
        route_id="R_ALPHA_INV_CLEAN",
    )
    pe_binding = telemetry_binding(
        telemetry,
        constant_id="proton_electron_ratio",
        route_id="R_P_OVER_E_LIVE",
    )
    boundaries = {
        "B_omega_whole_retained_residue": {
            "binding_status": "ACTIVE_SEATED",
            "authority_status": "SEATED",
            "kind": "EQUALITY_CLOSURE",
            "equation": omega_seat["equations"]["closure"],
            "satisfied": math.isclose(omega + rho, 1.0, rel_tol=0.0, abs_tol=1e-12),
            "computational_residual": 1.0 - omega - rho,
        },
        "B_quarter_identity": {
            "binding_status": "ACTIVE_SEATED",
            "authority_status": "SEATED",
            "kind": "SHARED_IDENTITY",
            "equation": spine["identity"]["expression"],
            "satisfied": math.isclose(quarter_left, 0.25, rel_tol=0.0, abs_tol=1e-12)
            and math.isclose(quarter_right, 0.25, rel_tol=0.0, abs_tol=1e-12),
            "computational_residual": max(abs(quarter_left - 0.25), abs(quarter_right - 0.25)),
        },
        "B_alpha_clean": {
            "binding_status": (
                "RUNTIME_TELEMETRY_BOUND_CANDIDATE"
                if alpha_binding["binding_valid"]
                else "OPEN_CANDIDATE"
            ),
            "authority_status": "OPEN_CANDIDATE",
            "kind": "EQUALITY_BOUNDARY",
            "equation": audit["alpha_boundary_equation"],
            "satisfied": None,
            "runtime_binding": alpha_binding,
            "remaining_obligation": "compile the selector predicate over the bound runtime witness",
        },
        "B_pe_live_selector": {
            "binding_status": (
                "RUNTIME_TELEMETRY_BOUND_CANDIDATE"
                if pe_binding["binding_valid"]
                else "OPEN_CANDIDATE"
            ),
            "authority_status": "OPEN_CANDIDATE",
            "kind": "INTERVAL_SELECTOR",
            "equation": audit["pe_selector_equation"],
            "satisfied": None,
            "runtime_binding": pe_binding,
            "remaining_obligation": "compile the selector predicate over the bound runtime witness",
        },
    }
    return {
        "schema": "pie-live-constants-boundary-interface-v0.1",
        "source": str(CONSTANTS_IMPORT_PATH),
        "boundaries": boundaries,
        "executable_boundary_ids": sorted(
            boundary_id
            for boundary_id, boundary in boundaries.items()
            if boundary["binding_status"] == "ACTIVE_SEATED"
        ),
        "runtime_witness_bound_candidate_ids": sorted(
            boundary_id
            for boundary_id, boundary in boundaries.items()
            if boundary["binding_status"] == "RUNTIME_TELEMETRY_BOUND_CANDIDATE"
        ),
        "open_candidate_ids": sorted(
            boundary_id
            for boundary_id, boundary in boundaries.items()
            if boundary["authority_status"] == "OPEN_CANDIDATE"
        ),
        "promotion_claim": "NONE",
        "boundary_rule": (
            "runtime telemetry may bind a witness while selector authority remains open; "
            "only ACTIVE_SEATED boundaries constrain legality"
        ),
    }


def build_candidate_plan(action_class: str, surface: str) -> dict[str, Any]:
    node_ids = [
        "request_aperture",
        "translate_demand",
        "failure_reintegrate",
        "sort_action_surface",
        f"surface::{action_class}",
        "active_follow_on",
        "recover_transition",
        "close_transaction",
    ]
    return {
        "plan_id": f"Gamma::{action_class}",
        "proposal_score": 0.0,
        "proposal_score_source": "LIVE_POLICY_SCORE_NOT_REQUIRED_FOR_LEGALITY",
        "nodes": [
            {
                "node_id": node_id,
                "owner": surface if node_id == f"surface::{action_class}" else node_id,
                "owner_exists": True,
            }
            for node_id in node_ids
        ],
        "edges": [
            {"source": source, "target": target}
            for source, target in zip(node_ids, node_ids[1:])
        ],
        "guards": [
            {
                "guard_id": "request_aperture_instantiated",
                "kind": "equals",
                "path": "request.aperture_status",
                "expected": "REQUEST_APERTURE_INSTANTIATED",
                "failure_class": "MISBOUND",
            },
            {
                "guard_id": "derived_action_matches",
                "kind": "equals",
                "path": "request.action_class",
                "expected": action_class,
                "failure_class": "UNDER_SPECIFIED",
            },
            {
                "guard_id": "sort_coverage_complete",
                "kind": "truthy",
                "path": "system.sort_coverage_complete",
                "failure_class": "MISBOUND",
            },
            {
                "guard_id": "surface_seated",
                "kind": "truthy",
                "path": f"surfaces.{action_class}.seated",
                "failure_class": "MISSING",
            },
            {
                "guard_id": "trace_lossless",
                "kind": "truthy",
                "path": "system.trace_lossless",
                "failure_class": "UNDER_SPECIFIED",
            },
            {
                "guard_id": "transition_recoverable",
                "kind": "truthy",
                "path": "system.recoverable",
                "failure_class": "UNDER_SPECIFIED",
            },
        ],
        "branch_conditions": [{"condition": "routed surface", "value": surface}],
        "failure_routes": [
            {
                "on": "guard failure or unresolved guard",
                "route": "FailureReintegrate -> MISSING | MISBOUND | UNDER_SPECIFIED",
            }
        ],
    }


def boundary_probe_plan(boundary_id: str) -> dict[str, Any]:
    return {
        "plan_id": f"Gamma::boundary_probe::{boundary_id}",
        "proposal_score": 0.0,
        "nodes": [
            {"node_id": "constants_layer", "owner_exists": True},
            {"node_id": "boundary_guard", "owner_exists": True},
        ],
        "edges": [{"source": "constants_layer", "target": "boundary_guard"}],
        "guards": [
            {
                "guard_id": f"guard::{boundary_id}",
                "kind": "boundary",
                "boundary_id": boundary_id,
                "failure_class": "UNDER_SPECIFIED",
            }
        ],
    }


def compile_live_shadow_plan(
    *,
    snapshot: dict[str, Any],
    request_aperture: dict[str, Any],
    loop_payload: dict[str, Any],
    bridge_module: Any,
    derivation_trace: dict[str, Any],
    three_state_runtime: dict[str, Any],
    actions: list[dict[str, Any]],
) -> dict[str, Any]:
    failure = (loop_payload.get("final_harness_receipt") or {}).get(
        "failure_reintegrate_receipt"
    ) or {}
    action_class = str(failure.get("next_action_class") or loop_payload.get("next_action_class") or "")
    action_surfaces = dict(bridge_module.ACTION_SURFACE)
    candidates = [
        build_candidate_plan(candidate_action, surface)
        for candidate_action, surface in sorted(action_surfaces.items())
    ]
    boundaries = build_constants_boundary_interface(snapshot)
    close_admission = three_state_runtime.get("close_admission") or {}
    recovery_state = str(close_admission.get("closure") or "")
    shared_context = {
        "system": {
            "sort_coverage_complete": bool(action_surfaces)
            and all(bool(surface) for surface in action_surfaces.values()),
            "trace_lossless": (derivation_trace.get("completeness") or {}).get("verdict")
            == "LOSSLESS_ROUTE_EXPORTED",
            "recoverable": bool(recovery_state) and "REJECT" not in recovery_state,
        },
        "surfaces": {
            candidate_action: {"seated": bool(surface)}
            for candidate_action, surface in action_surfaces.items()
        },
        "boundaries": boundaries["boundaries"],
    }
    before_context = {
        **shared_context,
        "request": {
            "aperture_status": request_aperture.get("status"),
            "action_class": "",
        },
    }
    live_context = {
        **shared_context,
        "request": {
            "aperture_status": request_aperture.get("status"),
            "action_class": action_class,
        },
    }
    before_plan_set = PLANNER.compile_legal_plans(candidates, before_context)
    live_plan_set = PLANNER.compile_legal_plans(candidates, live_context)
    probes = {
        boundary_id: PLANNER.compile_legal_plans(
            [boundary_probe_plan(boundary_id)],
            {"boundaries": boundaries["boundaries"]},
        )
        for boundary_id in boundaries["boundaries"]
    }
    receipt = {
        "schema": "pie-live-shadow-orchestration-v0.1",
        "execution_mode": "SHADOW_ONLY",
        "source_lane": "EPOCH_13_LANE_B_CYCLE_21",
        "candidate_plan_count": len(candidates),
        "derived_action_class": action_class,
        "surface_actions": actions,
        "before_plan_set": before_plan_set,
        "live_plan_set": live_plan_set,
        "request_affordance_delta": PLANNER.affordance_delta(before_plan_set, live_plan_set),
        "constants_boundary_interface": boundaries,
        "constant_boundary_probes": probes,
        "authority_boundary": {
            "executes_route": False,
            "mutates_lane_a": False,
            "promotes_candidate_boundary": False,
            "probability_admits_route": False,
        },
    }
    receipt["receipt_sha256"] = canonical_hash(receipt)
    return receipt


def complete_shadow_feedback(
    shadow_receipt: dict[str, Any],
    *,
    snapshot_before: dict[str, Any],
    snapshot_after: dict[str, Any],
    actions: list[dict[str, Any]],
    result_category: str,
    completed_at: str,
) -> dict[str, Any]:
    before_boundaries = shadow_receipt["constants_boundary_interface"]
    after_boundaries = build_constants_boundary_interface(snapshot_after)
    boundary_delta = {
        boundary_id: {
            "before": before_boundaries["boundaries"][boundary_id]["binding_status"],
            "after": after_boundaries["boundaries"][boundary_id]["binding_status"],
        }
        for boundary_id in before_boundaries["boundaries"]
        if before_boundaries["boundaries"][boundary_id]["binding_status"]
        != after_boundaries["boundaries"][boundary_id]["binding_status"]
    }
    state_delta = {
        "surface_mode": {
            "before": snapshot_before.get("mode"),
            "after": snapshot_after.get("mode"),
        },
        "result_category": result_category,
        "constant_boundary_binding_delta": boundary_delta,
    }
    action_receipt = {
        "actions": actions,
        "executed": bool(actions),
        "completed_at": completed_at,
    }
    feedback = PLANNER.feedback_packet(
        action_receipt=action_receipt,
        state_delta=state_delta,
        affordance=shadow_receipt["request_affordance_delta"],
    )
    return {
        "schema": "pie-live-shadow-orchestration-completion-v0.1",
        "feedback": feedback,
        "constants_boundary_interface_after": after_boundaries,
        "constant_boundary_binding_delta": boundary_delta,
        "promotion_claim": "NONE",
    }
