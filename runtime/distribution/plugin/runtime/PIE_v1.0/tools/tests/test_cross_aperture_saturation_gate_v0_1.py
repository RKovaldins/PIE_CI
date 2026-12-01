from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = PIE_ROOT / "orchestrator" / "run_tamagotchi_chat_loop_v0_1.py"
SPEC = importlib.util.spec_from_file_location("pie_cross_aperture_saturation_test_target", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def compiled_pull_up() -> dict:
    return {
        "compiled_successor": {
            "status": "COMPILED_TEMPORAL_PULLBACK_CURVATURE_REFINEMENT",
            "closure": "ACCEPTED_WITH_RESIDUE",
            "successor_compiled": True,
            "update_law": {
                "operator": "CurvatureRefine",
                "domain": "shared-readout candidate classes",
                "definition": "refine by transported curvature",
                "separator": {"coordinate": "transported_intrinsic_curvature", "gap": 0.5},
                "state_update": {"equivalence_relation": "REFINED"},
            },
            "parent_projection": {"recovers_parent": True},
            "carried_residue": ["open_law"],
            "consumed_residue": ["collision_to_lane_b_update_law"],
        }
    }


def test_novel_cross_aperture_child_reenters() -> None:
    result = MODULE.adjudicate_cross_aperture_saturation(
        "local_aperture_fixed_point",
        {"pre_collision_compare": {"same_fingerprint": False}},
        compiled_pull_up(),
        set(),
    )
    assert result["reenter"] is True
    assert result["stop_reason"] == "cross_aperture_successor_compiled"


def test_repeated_cross_aperture_child_admits_saturation() -> None:
    pull_up = compiled_pull_up()
    fingerprint = MODULE.compiled_successor_fingerprint(pull_up["compiled_successor"])
    result = MODULE.adjudicate_cross_aperture_saturation(
        "local_aperture_fixed_point",
        {"pre_collision_compare": {"same_fingerprint": False}},
        pull_up,
        {fingerprint},
    )
    assert result["reenter"] is False
    assert result["stop_reason"] == "cross_aperture_saturation"


def test_shared_cross_aperture_fingerprint_admits_saturation() -> None:
    result = MODULE.adjudicate_cross_aperture_saturation(
        "local_aperture_fixed_point",
        {"pre_collision_compare": {"same_fingerprint": True}},
        {"compiled_successor": {"successor_compiled": False}},
        set(),
    )
    assert result["reenter"] is False
    assert result["stop_reason"] == "cross_aperture_saturation"


def test_nonlocal_stop_passes_through() -> None:
    result = MODULE.adjudicate_cross_aperture_saturation(
        "closed",
        {"pre_collision_compare": {"same_fingerprint": False}},
        compiled_pull_up(),
        set(),
    )
    assert result["cross_aperture_checked"] is False
    assert result["stop_reason"] == "closed"
