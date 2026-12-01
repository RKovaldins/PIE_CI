from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_module(name: str, relative_path: str):
    path = ROOT / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


TRANSLATOR = load_module(
    "test_world_binding_translator",
    "orchestrator/run_operational_demand_translation_v0_1.py",
)
CHAT = load_module(
    "test_world_binding_chat",
    "orchestrator/run_tamagotchi_chat_loop_v0_1.py",
)
BRIDGE = load_module(
    "test_world_binding_actuation",
    "orchestrator/run_pie_actuation_bridge_v0_1.py",
)


PROMPT = "Observe the current system and preserve a recoverable distinction."


def snapshot(preset: str, closure: float, residue: float, wound: float) -> dict:
    return {
        "mode": "world",
        "world": {
            "preset_id": preset,
            "running": True,
            "phase": "forming",
            "metrics": {
                "closure": closure,
                "carriedResidue": residue,
                "wound": wound,
                "memory": 0.8,
                "pressure": 0.0 if wound == 0.0 else 0.2,
            },
        },
        "circuit": {
            "selected_replay": "full_recovery",
            "connection_count": 5,
            "closure_status": "ACCEPTED",
            "recognized_name": "periodic_shift(+1)",
            "progress": 5,
        },
        "constants": {
            "selected_constant_id": "alpha_inv",
            "selected_route_id": "R_ALPHA_INV_CLEAN",
            "closure_status": "ACCEPTED_WITH_RESIDUE",
        },
    }


def translate(surface: dict) -> dict:
    return TRANSLATOR.build_receipt(
        PROMPT,
        typed_declared_inputs=CHAT.surface_snapshot_declared_inputs(surface),
    )


def cycle(translation: dict) -> dict:
    return CHAT.build_theory_cycle(
        prompt=PROMPT,
        translation=translation,
        harness={},
        compiler_payload={},
        actuation={},
        active_follow_on={},
        carrier_binding={},
        triad_focus={},
    )


def test_decimal_prompt_value_is_not_split_into_phantom_clauses() -> None:
    clauses = TRANSLATOR.split_clauses("capped at 0.3 Tg SO2. Preserve the limit.")
    assert clauses == ["capped at 0.3 Tg SO2", "Preserve the limit"]


def test_snapshot_is_admitted_as_typed_observed_clauses() -> None:
    receipt = translate(snapshot("crystal-garden", 1.0, 0.216, 0.0))
    cards = receipt["translation_form"]["declared_input_cards"]
    surface_cards = [row for row in cards if row["source_kind"] == "surface_snapshot"]

    assert surface_cards
    assert all(row["authority_state"] == "OBSERVED_SURFACE_STATE" for row in surface_cards)
    closure = next(row for row in surface_cards if row["source_path"] == "world.metrics.closure")
    assert closure["typed_value"] == 1.0
    assert closure["value_class"] == "closed"


def test_separator_kernel_can_read_world_state_clauses() -> None:
    receipt = translate(snapshot("crystal-garden", 1.0, 0.216, 0.0))
    result = BRIDGE.execute_separator_generator(receipt, "separator_search")

    assert result["executed"] is True
    assert result["selected_operator"] == "SeparateByValueClass"
    assert any(name.startswith("surface_") for name in result["survivor_pair"])


def test_fixed_prompt_produces_distinct_derivation_states_across_worlds() -> None:
    crystal_translation = translate(snapshot("crystal-garden", 1.0, 0.216, 0.0))
    ghost_translation = translate(snapshot("ghost-carry", 0.642, 0.659, 0.67))
    crystal_cycle = cycle(crystal_translation)
    ghost_cycle = cycle(ghost_translation)

    assert crystal_translation["translation_form"]["form_id"] != ghost_translation["translation_form"]["form_id"]
    assert crystal_cycle["variation"]["surface_state_clauses"] != ghost_cycle["variation"]["surface_state_clauses"]
    assert CHAT.cycle_fingerprint(crystal_cycle) != CHAT.cycle_fingerprint(ghost_cycle)


class TamagotchiWorldDerivationBindingTests(unittest.TestCase):
    def test_decimal_prompt_value_is_not_split_into_phantom_clauses(self) -> None:
        test_decimal_prompt_value_is_not_split_into_phantom_clauses()

    def test_snapshot_is_admitted_as_typed_observed_clauses(self) -> None:
        test_snapshot_is_admitted_as_typed_observed_clauses()

    def test_separator_kernel_can_read_world_state_clauses(self) -> None:
        test_separator_kernel_can_read_world_state_clauses()

    def test_fixed_prompt_produces_distinct_derivation_states_across_worlds(self) -> None:
        test_fixed_prompt_produces_distinct_derivation_states_across_worlds()


if __name__ == "__main__":
    unittest.main()
