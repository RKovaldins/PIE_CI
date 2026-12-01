from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = ROOT / "tools" / "run_core_mechanism_pull_up_v0_1.py"
SOURCE_PATH = (
    ROOT
    / "EPOCH 13"
    / "lanes"
    / "lane_b_interactive_derivation_v0_1"
    / "exports"
    / "LANE_B_CYCLE_19_SEAT_10_HESSIAN_COLLISION_RECEIPT_v0_1.json"
)


def load_tool():
    spec = importlib.util.spec_from_file_location("test_core_mechanism_pull_up", TOOL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {TOOL_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_cycle_19_pull_up() -> None:
    tool = load_tool()
    source = json.loads(SOURCE_PATH.read_text(encoding="utf-8-sig"))
    receipt = tool.build_pull_up_receipt(
        source,
        child_id="epoch_13_lane_b_cycle_19",
        source_path=str(SOURCE_PATH),
    )

    assert receipt["verdict"] == "CORE_MECHANISM_PULL_UP_ACCEPTED"
    assert receipt["plan_instance_sort"]["state_before"] == "PLAN_SEATED_INSTANCE_MISSING"
    assert receipt["plan_instance_sort"]["state_after"] == "EXECUTED_RECEIPTED"
    assert receipt["recovered_foundation_mechanism"]["owner"] == "HessianIntegrate"
    assert receipt["recovered_foundation_mechanism"]["operator"] == "CurvatureRefine"
    assert receipt["audit_source"]["new_test_created"] is False
    assert receipt["checks"]["same_audit_bound_to_child"] is True
    assert receipt["checks"]["parent_projection_recovers_parent"] is True
    assert receipt["checks"]["candidate_selection_unchanged"] is True
    assert receipt["local_mechanism_instance"]["deletion_replay"]["reopens_source_obstruction"] is True
    assert "collision_to_lane_b_update_law" in receipt["consumed_residue"]


def test_applied_instance_is_not_recreated() -> None:
    tool = load_tool()
    source = json.loads(SOURCE_PATH.read_text(encoding="utf-8-sig"))
    source["successor_compiled"] = True
    receipt = tool.build_pull_up_receipt(source, child_id="already_applied")

    assert receipt["plan_instance_sort"]["state_before"] == "PLAN_SEATED_INSTANCE_APPLIED"
    assert receipt["plan_instance_sort"]["state_after"] == "ALREADY_APPLIED"
    assert receipt["local_mechanism_instance"] is None
    assert receipt["verdict"] == "CORE_MECHANISM_PULL_UP_ACCEPTED"



def live_collision_fixture() -> tuple[dict, dict]:
    cycle = {"cycle_id": "shared_parent", "project": {"finding": "metric face"}}
    earlier = {
        "final_theory_cycle": cycle,
        "passes": [{"next_action_class": "metric_repair"}],
    }
    matched = {
        "executed": True,
        "matched_chart": True,
        "second_order_equal": False,
        "classification": "EXACT_SHARED_READOUT_DISTINCT_INTRINSIC_CURVATURE",
        "transported_responses": {
            "tilde_H_A": [[0.0]],
            "tilde_H_B": [[0.5]],
            "difference_B_minus_A": [[0.5]],
            "frobenius_gap": 0.5,
        },
        "carried_residue": ["shared_readout_does_not_imply_shared_intrinsic_curvature"],
    }
    dual = {
        "schema": "pie_dual_lane_pre_reply_cycle_v0_1",
        "turn_id": "turn_test",
        "lane_a": {"lane_id": "lane_a", "cycle": cycle},
        "lane_b": {
            "lane_id": "lane_b",
            "post_collision_compilation_used": False,
            "survivors": ["b1", "b2"],
        },
        "hessian_collision": {
            "compare_admission": "ADMITTED",
            "requirements": {
                "independent_parents": True,
                "INT_equal": True,
                "beta_equal": True,
                "I_thetaW_equal": True,
                "declared_observable": True,
                "candidate_values": True,
                "lane_a_target": True,
                "matched_second_order_response": True,
            },
            "interface": {
                "INT": {"equal": True},
                "beta": {"equal": True},
                "I_thetaW": {"equal": True},
            },
            "matched_second_order_response": matched,
            "carried_residue": ["shared_readout_does_not_imply_shared_intrinsic_curvature"],
        },
        "matched_second_order_response": matched,
        "compiled_successor": {
            "status": "NOT_COMPILED_COLLISION_UPDATE_LAW_REQUIRED",
            "parent_lane_a": "lane_a",
            "parent_lane_b": "lane_b",
            "parent_receipts_preserved": True,
            "intrinsic_measure_preserved": {"support": ["b1", "b2"]},
            "intrinsic_hessian_preserved": {"frobenius_norm": 0.5},
            "carried_residue": ["collision_to_lane_b_update_law"],
        },
    }
    return dual, earlier


def test_live_collision_temporal_pull_up_is_primitive_gated() -> None:
    tool = load_tool()
    dual, earlier = live_collision_fixture()
    receipt = tool.build_post_collision_temporal_pull_up(
        dual,
        earlier,
        child_id="live_collision_child",
    )

    assert receipt["verdict"] == "POST_COLLISION_TEMPORAL_PULL_UP_ACCEPTED"
    assert receipt["temporal_pullback"]["result"]["status"] == "temporally_recoverable_missing"
    assert receipt["primitive_validity_gate"]["admitted"] is True
    assert receipt["boundary"]["autofix_can_fix_itself"] is False
    assert receipt["boundary"]["first_validity_authority"] == "PrimitiveGenerator"
    assert receipt["compiled_successor"]["successor_compiled"] is True
    assert receipt["compiled_successor"]["candidate_selection"] == "UNCHANGED"
    assert "collision_to_lane_b_update_law" in receipt["compiled_successor"]["consumed_residue"]


def test_invalid_primitive_gate_blocks_autofix_before_instantiation() -> None:
    tool = load_tool()
    dual, earlier = live_collision_fixture()
    receipt = tool.build_post_collision_temporal_pull_up(
        dual,
        earlier,
        child_id="invalid_primitive_child",
        primitive_domain_override="",
    )

    assert receipt["verdict"] == "POST_COLLISION_TEMPORAL_PULL_UP_OPEN_CARRIED"
    assert receipt["primitive_validity_gate"]["admitted"] is False
    assert "admissible domain not typed" in receipt["primitive_validity_gate"]["evaluation"]["positive_gaps"]
    assert receipt["core_mechanism_pull_up"] is None
    assert receipt["compiled_successor"]["successor_compiled"] is False