from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = PIE_ROOT / "orchestrator" / "run_pie_live_shadow_orchestration_v0_1.py"


def load_module():
    spec = importlib.util.spec_from_file_location("test_live_shadow_orchestration_module", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load live shadow orchestration module")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


LIVE = load_module()


class BridgeStub:
    ACTION_SURFACE = {
        "close": "Close_one",
        "metric_repair": "CompareRecoverably",
    }


def alpha_snapshot() -> dict:
    return {
        "mode": "constants",
        "constants": {
            "selected_constant_id": "alpha_inv",
            "selected_route_id": "R_ALPHA_INV_CLEAN",
            "closure_status": "ACCEPTED_WITH_RESIDUE",
            "telemetry": {
                "schema": "epoch-11-lane-b-constant-route-monitor-receipt-v0.1",
                "event_id": "EVT_ALPHA",
                "constant_id": "alpha_inv",
                "route_id": "R_ALPHA_INV_CLEAN",
                "closure_status": "ACCEPTED_WITH_RESIDUE",
                "raw_value": 137.03577194000158,
                "normalized_value": 137.0360816202444,
                "residual": {"absolute_ppm": 0.6016174209921843},
                "residue": ["nonzero_constant_reconciliation_residue_carried"],
                "route_states": ["RECONCILED_OR_CARRIED"],
                "provenance": ["source.json"],
            },
        },
    }


def test_runtime_witness_binds_without_promoting_selector() -> None:
    interface = LIVE.build_constants_boundary_interface(alpha_snapshot())
    boundary = interface["boundaries"]["B_alpha_clean"]
    assert boundary["binding_status"] == "RUNTIME_TELEMETRY_BOUND_CANDIDATE"
    assert boundary["authority_status"] == "OPEN_CANDIDATE"
    assert boundary["satisfied"] is None
    assert boundary["runtime_binding"]["binding_valid"] is True
    assert interface["promotion_claim"] == "NONE"


def test_bound_candidate_remains_open_to_legality() -> None:
    interface = LIVE.build_constants_boundary_interface(alpha_snapshot())
    probe = LIVE.PLANNER.compile_legal_plans(
        [LIVE.boundary_probe_plan("B_alpha_clean")],
        {"boundaries": interface["boundaries"]},
    )
    assert probe["plan_class"] == "NO_ROUTE"
    assert len(probe["open_routes"]) == 1
    assert probe["diagnosis"]["class"] == "UNDER_SPECIFIED"


def test_live_request_forces_only_its_lawful_route() -> None:
    shadow = LIVE.compile_live_shadow_plan(
        snapshot=alpha_snapshot(),
        request_aperture={"status": "REQUEST_APERTURE_INSTANTIATED"},
        loop_payload={
            "final_harness_receipt": {
                "failure_reintegrate_receipt": {"next_action_class": "close"}
            }
        },
        bridge_module=BridgeStub,
        derivation_trace={"completeness": {"verdict": "LOSSLESS_ROUTE_EXPORTED"}},
        three_state_runtime={"close_admission": {"closure": "ACCEPTED_WITH_RESIDUE"}},
        actions=[],
    )
    assert shadow["live_plan_set"]["plan_class"] == "FORCED"
    assert shadow["live_plan_set"]["legal_plan_count"] == 1
    assert shadow["live_plan_set"]["legal_plans"][0]["plan_id"] == "Gamma::close"
    assert shadow["authority_boundary"]["executes_route"] is False


def test_completion_reports_candidate_binding_delta() -> None:
    before = {"mode": "constants", "constants": {"telemetry": None}}
    shadow = LIVE.compile_live_shadow_plan(
        snapshot=before,
        request_aperture={"status": "REQUEST_APERTURE_INSTANTIATED"},
        loop_payload={
            "final_harness_receipt": {
                "failure_reintegrate_receipt": {"next_action_class": "close"}
            }
        },
        bridge_module=BridgeStub,
        derivation_trace={"completeness": {"verdict": "LOSSLESS_ROUTE_EXPORTED"}},
        three_state_runtime={"close_admission": {"closure": "ACCEPTED"}},
        actions=[{"type": "run_route"}],
    )
    completion = LIVE.complete_shadow_feedback(
        shadow,
        snapshot_before=before,
        snapshot_after=alpha_snapshot(),
        actions=[{"type": "run_route"}],
        result_category="improved",
        completed_at="2026-08-28T00:00:00+00:00",
    )
    delta = completion["constant_boundary_binding_delta"]["B_alpha_clean"]
    assert delta["before"] == "OPEN_CANDIDATE"
    assert delta["after"] == "RUNTIME_TELEMETRY_BOUND_CANDIDATE"
    assert completion["promotion_claim"] == "NONE"
