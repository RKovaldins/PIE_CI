from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]


def load_module(relative_path: str, module_name: str):
    path = PIE_ROOT / relative_path
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TRANSLATOR = load_module(
    "orchestrator/run_operational_demand_translation_v0_1.py",
    "pie_request_aperture_test_translator",
)
REQUEST_APERTURE = load_module(
    "orchestrator/run_pie_request_aperture_v0_1.py",
    "pie_request_aperture_test_target",
)
BRIDGE = load_module(
    "orchestrator/run_pie_actuation_bridge_v0_1.py",
    "pie_request_aperture_test_bridge",
)
CHAT = load_module(
    "orchestrator/run_tamagotchi_chat_loop_v0_1.py",
    "pie_request_aperture_test_chat",
)


def make_aperture(prompt: str) -> tuple[dict, dict]:
    translation = TRANSLATOR.build_receipt(prompt)
    aperture = REQUEST_APERTURE.instantiate(prompt, translation, {})
    return aperture, REQUEST_APERTURE.bind_translation(translation, aperture)


def test_distinct_prompts_get_distinct_local_apertures() -> None:
    first, first_translation = make_aperture("yo")
    second, second_translation = make_aperture(
        "Preserve the charge invariant and compare the observed evidence."
    )

    assert first["aperture_id"] != second["aperture_id"]
    assert first["request_digest"] != second["request_digest"]
    assert first["primitive_equivalence_class"] == second["primitive_equivalence_class"]
    assert first["projection_owner"]["coordinates"] == [
        "place_cut",
        "recover_basis",
        "evaluate_read",
    ]
    assert (
        first_translation["translation_form"]["domain_binding"]["domain_id"]
        == first["aperture_id"]
    )
    assert (
        second_translation["translation_form"]["domain_binding"]["domain_id"]
        == second["aperture_id"]
    )
    assert first["structural_signature"] != second["structural_signature"]


def test_close_one_requires_the_request_aperture_binding() -> None:
    aperture, translation = make_aperture("Preserve the charge invariant.")
    for field in translation["translation_form"]["domain_fields"]:
        field["state"] = "SEATED"
    translation["residue_packet"] = None

    accepted = BRIDGE.execute_close_one(translation, "close")
    assert accepted["executed"] is True
    assert accepted["request_aperture_bound"] is True
    assert accepted["closure_subject"] == aperture["aperture_id"]

    mismatched = copy.deepcopy(translation)
    mismatched["translation_form"]["domain_binding"]["domain_id"] = "wrong_aperture"
    refused = BRIDGE.execute_close_one(mismatched, "close")
    assert refused["executed"] is False
    assert refused["request_aperture_bound"] is False
    assert "request_aperture_binding_mismatch" in refused["carried_residue"]


def test_theory_cycle_carries_request_identity_to_close() -> None:
    aperture, translation = make_aperture("Recover the residue after transport.")
    harness = {
        "failure_packet": {"indicators": {}},
        "failure_reintegrate_receipt": {
            "primary_obstruction": "none",
            "next_action_class": "close",
            "compiled_next_pressure": {},
        },
        "governor_stage": "SHADOW_COMPARE",
        "verdict": "HONEST_HELPER_SCOPE_ONLY",
    }
    actuation = {
        "action_class": "close",
        "routed_surface": "Close_one",
        "execution": {
            "primitive": "Close_one",
            "finding": "request-relative close",
            "closure": "ACCEPTED",
        },
    }
    cycle = CHAT.build_theory_cycle(
        prompt="Recover the residue after transport.",
        translation=translation,
        harness=harness,
        compiler_payload={
            "compiler_target": {"action_support": "A"},
            "warped_brane_metric": {"coordinates": ["action_field", "law", "residue"]},
        },
        actuation=actuation,
        active_follow_on={"verdict": "ACTIVE_FOLLOW_ON_EXECUTED"},
        carrier_binding={
            "law_id": "test_carrier",
            "shared_support": {"kind": "test", "topology": "test"},
        },
        triad_focus={"phase": "A2", "read": "action / field / generator face"},
        request_aperture=aperture,
    )

    assert cycle["request_aperture"]["aperture_id"] == aperture["aperture_id"]
    assert aperture["aperture_id"] in cycle["generic_engine"]["read"]
    assert aperture["aperture_id"] in cycle["close"]["read"]
    assert cycle["stage_chain"].startswith("request_aperture -> invariants")

