from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]
TARGET = PIE_ROOT / "orchestrator" / "run_pie_three_state_runtime_v0_1.py"


def load_target():
    spec = importlib.util.spec_from_file_location("test_three_state_runtime_target", TARGET)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


RUNTIME = load_target()


def aperture() -> dict:
    return {
        "aperture_id": "request_aperture_test",
        "closure_subject": "request_aperture_test",
    }


def trace(*operators: str) -> dict:
    transitions = [
        {
            "pass": index,
            "from": f"hole_{index}",
            "operator": operator,
            "follow_on": "EXECUTED",
            "to": f"hole_{index + 1}",
        }
        for index, operator in enumerate(operators, start=1)
    ]
    return {
        "terminal": {
            "classification": "COMPLETED_DERIVATION",
            "stop_condition": "closed",
            "resolved_obstruction_transitions": transitions,
            "surviving_route": {"closure": "ACCEPTED_WITH_RESIDUE"},
            "minimal_open_hole": None,
        },
        "dual_lane_collision": {
            "hessian_collision": {
                "status": "HESSIAN_COMPARE_ADMITTED",
                "compare_admission": "ADMITTED",
            },
            "matched_second_order_response": {
                "classification": "DISTINCT_INTRINSIC_CURVATURE",
                "frobenius_gap": 0.5,
            },
        },
    }


def test_full_oscillation() -> None:
    receipt = RUNTIME.build_runtime_receipt(
        turn_id="turn_test",
        request_aperture=aperture(),
        derivation_trace=trace(
            "primitive_generator_separator_path",
            "runtime_sort_phase",
            "TemporalPullback -> PrimitiveValidity -> CoreMechanismPullUp",
        ),
    )
    assert receipt["status"] == "THREE_STATE_RUNTIME_FULL_OSCILLATION"
    assert receipt["state_sequence"] == ["UNRESOLVED", "INTERFACE", "SELECTED", "UNRESOLVED"]
    assert receipt["motion_sequence"] == ["GenerateSeparator", "SortIdentify", "PullbackInstantiate"]
    assert receipt["generation"] == 1
    assert receipt["transitions"][1]["hessian_pressure"]["frobenius_gap"] == 0.5
    assert receipt["transitions"][2]["parent_projection"]["generation_advanced"] is True
    assert receipt["boundary"]["hessian_is_state_pressure_not_state"] is True
    assert receipt["boundary"]["close_is_admission_not_state"] is True


def test_partial_oscillation() -> None:
    receipt = RUNTIME.build_runtime_receipt(
        turn_id="turn_partial",
        request_aperture=aperture(),
        derivation_trace=trace("primitive_generator_separator_path", "runtime_sort_phase"),
    )
    assert receipt["status"] == "THREE_STATE_RUNTIME_PARTIAL_OSCILLATION"
    assert receipt["state_sequence"] == ["UNRESOLVED", "INTERFACE", "SELECTED"]
    assert receipt["generation"] == 0


def test_sort_then_pullback_starts_at_interface() -> None:
    receipt = RUNTIME.build_runtime_receipt(
        turn_id="turn_reentry",
        request_aperture=aperture(),
        derivation_trace=trace(
            "runtime_sort_phase",
            "TemporalPullback -> PrimitiveValidity -> CoreMechanismPullUp",
        ),
    )
    assert receipt["state_sequence"] == ["INTERFACE", "SELECTED", "UNRESOLVED"]
    assert receipt["generation"] == 1


def test_no_motion_holds_previous_state() -> None:
    previous = RUNTIME.default_session_state()
    previous["generation"] = 3
    previous["current_state"] = {
        "state_id": "prior_selected",
        "role": "SELECTED",
        "generation": 3,
    }
    receipt = RUNTIME.build_runtime_receipt(
        turn_id="turn_held",
        request_aperture=aperture(),
        derivation_trace=trace(),
        previous_runtime=previous,
    )
    assert receipt["status"] == "THREE_STATE_RUNTIME_HELD"
    assert receipt["state_sequence"] == ["SELECTED"]
    assert receipt["current_state"]["parent_state_id"] == "prior_selected"
    assert receipt["generation"] == 3


def test_active_question_runtime_drives_existing_operators() -> None:
    runtime = RUNTIME.begin_question_runtime(
        turn_id="turn_active",
        request_aperture=aperture(),
    )
    assert RUNTIME.select_action_class(runtime, "metric_repair") == "separator_generation"

    separator = {
        "schema": "pie_actuation_receipt_v0_1",
        "action_class": "separator_generation",
        "routed_surface": "PrimitiveGenerator",
        "execution": {
            "primitive": "primitive_generator_separator_path",
            "executed": True,
            "finding": "separator generated",
            "closure": "ACCEPTED_WITH_RESIDUE",
            "carried_residue": [],
        },
        "verdict": "ACTUATED",
    }
    assert RUNTIME.apply_actuation(runtime, separator) is True
    assert RUNTIME.current_role(runtime) == "INTERFACE"
    assert RUNTIME.select_action_class(runtime, "metric_repair") == "separator_search"

    sort = {
        "schema": "pie_actuation_receipt_v0_1",
        "action_class": "separator_search",
        "routed_surface": "Sort_2",
        "execution": {
            "primitive": "runtime_sort_phase",
            "executed": True,
            "finding": "class identified",
            "closure": "ACCEPTED_WITH_RESIDUE",
            "carried_residue": [],
        },
        "verdict": "ACTUATED",
    }
    assert RUNTIME.apply_actuation(runtime, sort) is True
    assert RUNTIME.current_role(runtime) == "SELECTED"

    pullback = {
        "schema": "pie-post-collision-temporal-pull-up-v0.1",
        "verdict": "POST_COLLISION_TEMPORAL_PULL_UP_ACCEPTED",
        "compiled_successor": {
            "successor_compiled": True,
            "status": "COMPILED",
            "carried_residue": [],
        },
    }
    assert RUNTIME.apply_pullback(runtime, pullback) is True
    assert RUNTIME.current_role(runtime) == "UNRESOLVED"
    assert runtime["motion_sequence"] == ["GenerateSeparator", "SortIdentify", "PullbackInstantiate"]
    assert runtime["generation"] == 1
