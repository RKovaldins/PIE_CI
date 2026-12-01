from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]


def load_module(relative_path: str, name: str):
    path = PIE_ROOT / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TRANSLATOR = load_module(
    "orchestrator/run_operational_demand_translation_v0_1.py",
    "test_operator_realization_translator",
)
HARNESS = load_module(
    "orchestrator/run_honest_self_improvement_harness_v0_1.py",
    "test_operator_realization_harness",
)
FAILURE = load_module(
    "tools/run_failure_reintegrate_v0_1.py",
    "test_operator_realization_failure",
)
BRIDGE = load_module(
    "orchestrator/run_pie_actuation_bridge_v0_1.py",
    "test_operator_realization_bridge",
)
ACTIVE = load_module(
    "orchestrator/pie_active_instantiation_common_v0_1.py",
    "test_operator_realization_active",
)
RUNTIME = load_module(
    "orchestrator/run_pie_three_state_runtime_v0_1.py",
    "test_operator_realization_runtime",
)


def translation_with_diagnostic(diagnostic: str) -> dict:
    receipt = TRANSLATOR.build_receipt("Preserve the invariant and compare the evidence.")
    for row in receipt["translation_form"]["domain_fields"]:
        row["state"] = "SEATED"
        row["realization_diagnostic"] = {
            "class": "SUFFICIENT",
            "operation": "USE",
        }
    target = receipt["translation_form"]["domain_fields"][0]
    target["state"] = {
        "UNDER_SPECIFIED": "PARTIAL_REQUIRES_CONFIRMATION",
        "MISBOUND": "SEATED",
        "MISSING": "REQUIRED_UNSEATED",
    }[diagnostic]
    target["realization_diagnostic"] = {
        "class": diagnostic,
        "operation": {
            "UNDER_SPECIFIED": "REFINE",
            "MISBOUND": "REBIND",
            "MISSING": "ADD",
        }[diagnostic],
    }
    receipt["residue_packet"] = None
    return receipt


def reintegration_read(diagnostic: str) -> dict:
    packet = HARNESS.build_failure_packet(
        "Preserve the invariant and compare the evidence.",
        translation_with_diagnostic(diagnostic),
        {"fail_count": 0},
        {"blocked_scope": []},
    )
    return FAILURE.build_receipt(packet, input_path="INLINE::TEST")


def test_realization_states_are_not_collapsed_to_missing() -> None:
    assert TRANSLATOR.realization_diagnostic("REQUIRED_UNSEATED", None)["class"] == "MISSING"
    assert (
        TRANSLATOR.realization_diagnostic("PARTIAL_REQUIRES_CONFIRMATION", {"trace": "present"})["class"]
        == "UNDER_SPECIFIED"
    )
    assert (
        TRANSLATOR.realization_diagnostic(
            "SEATED",
            {"trace": "present"},
            {"capability_exists": True, "binding_active": False},
        )["class"]
        == "MISBOUND"
    )
    assert TRANSLATOR.realization_diagnostic("SEATED", {"trace": "present"})["class"] == "SUFFICIENT"


def test_failure_reintegration_routes_refine_rebind_and_add_separately() -> None:
    under_specified = reintegration_read("UNDER_SPECIFIED")
    misbound = reintegration_read("MISBOUND")
    missing = reintegration_read("MISSING")

    assert under_specified["primary_obstruction"] == "under_specified"
    assert under_specified["next_action_class"] == "operator_refinement"
    assert misbound["primary_obstruction"] == "misbound"
    assert misbound["next_action_class"] == "operator_rebinding"
    assert missing["primary_obstruction"] == "missing_seat"
    assert missing["next_action_class"] == "seat_recovery"


def test_pull_up_materializes_refinement_on_the_same_field() -> None:
    translation = translation_with_diagnostic("UNDER_SPECIFIED")
    actuation = BRIDGE.build_receipt("operator_refinement", translation)
    assert actuation["routed_surface"] == "CoreMechanismPullUp"
    assert actuation["sort"]["coverage_complete"] is True
    receipt = ACTIVE.run_follow_on(
        action_class="operator_refinement",
        actuation_receipt=actuation,
        translation_receipt=translation,
    )

    assert receipt["scripts_selected"] == []
    assert receipt["verdict"] == "ACTIVE_FOLLOW_ON_EXECUTED"
    assert len(receipt["local_seat_instances"]) == 1
    instance = receipt["local_seat_instances"][0]
    assert instance["field_id"] == translation["translation_form"]["domain_fields"][0]["field_id"]
    assert instance["response"]["operation"] == "REFINE"
    assert instance["response"]["same_seat"] is True

    successor = TRANSLATOR.build_receipt(
        "Preserve the invariant and compare the evidence.",
        receipt["local_seat_instances"],
    )
    repaired = next(
        row
        for row in successor["translation_form"]["domain_fields"]
        if row["field_id"] == instance["field_id"]
    )
    assert repaired["realization_diagnostic"]["class"] == "SUFFICIENT"


def test_refinement_object_persists_into_the_next_question_world() -> None:
    aperture = {"aperture_id": "A-test", "closure_subject": "A-test"}
    runtime = RUNTIME.begin_question_runtime(turn_id="turn_a", request_aperture=aperture)
    count = RUNTIME.record_local_realizations(
        runtime,
        {
            "local_seat_instances": [
                {
                    "field_id": "comparison_scale",
                    "state": "SEATED",
                    "realization_state": "LOCAL_INSTANCE_CALLABLE",
                    "response": {"operation": "REFINE", "operator": "CoreMechanismPullUp"},
                }
            ]
        },
    )
    session = RUNTIME.session_state(runtime)
    successor = RUNTIME.begin_question_runtime(
        turn_id="turn_b",
        request_aperture={"aperture_id": "B-test", "closure_subject": "B-test"},
        previous_runtime=session,
    )

    assert count == 1
    assert successor["derivation_world"]["intervention_count"] == 1
    assert any(
        obj.get("kind") == "local_operator_realization"
        for obj in successor["derivation_world"]["objects"].values()
    )
