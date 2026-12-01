from __future__ import annotations

import copy
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


PIE_ROOT = Path(__file__).resolve().parents[1]
DUAL_RUNNER_PATH = PIE_ROOT / "orchestrator" / "run_pie_dual_lane_pre_reply_cycle_v0_1.py"
DUAL_RUN_DIR = PIE_ROOT / "runs" / "pie_dual_lane_pre_reply_cycle_v0_1"
CHAT_TURN_DIR = PIE_ROOT / "runs" / "tamagotchi_chat_loop_v0_1" / "turns"
RUN_DIR = PIE_ROOT / "runs" / "pie_dual_lane_system_perturbation_v0_1"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DUAL = load_module(DUAL_RUNNER_PATH, "pie_dual_lane_perturbation_target_v0_1")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def latest_dual_receipt() -> Path:
    paths = sorted(DUAL_RUN_DIR.glob("*_dual_lane_pre_reply_receipt_v0_1.json"))
    if not paths:
        raise FileNotFoundError("No dual-lane receipt exists")
    return paths[-1]


def evaluate(payload: dict[str, Any]) -> dict[str, Any]:
    return DUAL.coherence_read(
        "perturbation audit demand",
        payload.get("lane_a") or {},
        payload.get("lane_b") or {},
        payload.get("collision") or {},
        payload.get("hessian_collision") or {},
        payload.get("compiled_successor") or {},
    )


def mutate(payload: dict[str, Any], operation: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    child = copy.deepcopy(payload)
    operation(child)
    return child


def main() -> int:
    source_path = latest_dual_receipt()
    source = read_json(source_path)
    baseline = evaluate(source)
    cases: list[tuple[str, str, Callable[[dict[str, Any]], None]]] = [
        ("collapse_lane_identity", "lane_independence", lambda p: p["lane_b"].__setitem__("fingerprint", p["lane_a"].get("fingerprint"))),
        ("delete_lane_b", "two_lanes_spawned", lambda p: p.__setitem__("lane_b", {})),
        ("delete_lane_a_return", "lane_a_return_live", lambda p: p["lane_a"].__setitem__("known_laws", [])),
        ("delete_lane_b_nonreturn", "lane_b_nonreturn_live", lambda p: p["lane_b"].__setitem__("topology", "cyclic_return")),
        ("erase_lane_b_open_laws", "lane_b_open_laws_carried", lambda p: p["lane_b"].__setitem__("open_law_slots", [])),
        ("premature_post_collision_lane", "stage_boundary_preserved", lambda p: p["lane_b"].__setitem__("post_collision_compilation_used", True)),
        ("delete_shared_interface", "shared_interface_candidate_carried", lambda p: p["collision"]["interface_candidate"]["INT"].__setitem__("equal", False)),
        ("erase_hessian_admission", "hessian_admission_honest", lambda p: p["hessian_collision"].__setitem__("compare_admission", "")),
        ("delete_separator", "separator_executed", lambda p: p["collision"].__setitem__("separator_operator", "")),
        ("erase_carried_residue", "residue_honesty", lambda p: p["hessian_collision"].__setitem__("carried_residue", [])),
        ("delete_response_material", "response_material_available", lambda p: (p["lane_a"].__setitem__("findings", []), p["lane_b"].__setitem__("findings", []))),
    ]
    results = []
    for case_id, expected_coordinate, operation in cases:
        child = mutate(source, operation)
        observed = evaluate(child)
        detected = observed["coordinates"].get(expected_coordinate) == 0.0 and observed["score"] < baseline["score"]
        results.append({
            "case_id": case_id,
            "expected_failed_coordinate": expected_coordinate,
            "baseline_score": baseline["score"],
            "perturbed_score": observed["score"],
            "coordinates": observed["coordinates"],
            "detected": detected,
        })

    turn_id = str(source.get("turn_id") or "")
    turn_path = CHAT_TURN_DIR / f"{turn_id}.json"
    turn = read_json(turn_path) if turn_path.exists() else {}
    epoch_13 = turn.get("epoch_13") or {}
    memory = epoch_13.get("memory") or {}
    feedback = epoch_13.get("memory_feedback") or {}
    parent_snapshot = Path(str(memory.get("parent_snapshot_path") or ""))
    feedback_snapshot = Path(str(feedback.get("parent_snapshot_path") or ""))
    live_state_path = Path(str(turn.get("epoch_13_live_state_path") or ""))
    live_state_payload = read_json(live_state_path) if live_state_path.exists() else {}
    derivation_trace = turn.get("derivation_trace") or {}
    derivation_trace_path = Path(str(derivation_trace.get("receipt_path") or ""))
    integration_checks = {
        "baseline_all_coordinates_live": all(value == 1.0 for value in baseline.get("coordinates", {}).values()),
        "all_perturbations_detected": all(row["detected"] for row in results),
        "reply_is_single_native_response": bool(str(turn.get("reply") or "").strip()) and "Direct:" not in str(turn.get("reply")) and "Intuitive:" not in str(turn.get("reply")),
        "reply_not_separator_status_only": "missing_separator" not in str(turn.get("reply", "")).lower(),
        "append_only_parent_snapshot_exists": bool(memory.get("parent_snapshot_path")) and parent_snapshot.exists(),
        "pre_reply_learning_executed": memory.get("verdict") == "RESIDENT_PRE_REPLY_LEARNING_EXECUTED",
        "completion_feedback_applied": feedback.get("verdict") in {"COMPLETION_FEEDBACK_APPLIED", "COMPLETION_FEEDBACK_CARRIED_NO_TARGET"},
        "completion_parent_snapshot_exists": bool(feedback.get("parent_snapshot_path")) and feedback_snapshot.exists(),
        "dual_lane_receipt_linked_to_turn": bool(turn.get("dual_lane")) and turn.get("dual_lane", {}).get("turn_id") == turn_id,
        "pre_collision_lane_b_preserved": (source.get("lane_b") or {}).get("lane_id") == "lane_b_open_dag_pre_collision",
        "hessian_gate_precedes_successor": source.get("stage_order", []).index("hessian_collision") < source.get("stage_order", []).index("conditional_successor_compile"),
        "compiled_successor_is_conditional": (source.get("compiled_successor") or {}).get("status") in {"NOT_COMPILED_COLLISION_OPEN", "NOT_COMPILED_COLLISION_UPDATE_LAW_REQUIRED"},
        "immutable_live_state_child_exists": live_state_path.exists() and live_state_path.parent.name == "live_state_generations",
        "live_state_projects_to_parent": bool((live_state_payload.get("live_state_ancestry") or {}).get("parent_state_path")),
        "lossless_derivation_trace_written": derivation_trace_path.exists() and derivation_trace.get("completeness", {}).get("verdict") == "LOSSLESS_ROUTE_EXPORTED",
        "terminal_route_or_hole_exposed": derivation_trace.get("terminal_classification") == "COMPLETED_DERIVATION" or bool(derivation_trace.get("exact_failure_or_hole")),
    }
    passed = all(integration_checks.values())
    verdict = "ORCHESTRATION_SCALE_REORG_CORE_OPERATOR_REUSED" if passed else "DUAL_LANE_REORG_INCOMPLETE"
    payload = {
        "schema": "pie_dual_lane_system_perturbation_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_receipt_path": str(source_path),
        "source_turn_path": str(turn_path),
        "baseline": baseline,
        "perturbations": results,
        "integration_checks": integration_checks,
        "system_scale_read": {
            "chat_orchestration": "reorganized",
            "core_operator_ring": "reused",
            "lane_a": "cyclic return preserved",
            "lane_b": "independent acyclic pre-collision lane added by default",
            "hessian": "collision gate precedes any constrained MaxEnt successor",
            "shared_receipts": "append-only support; not a lane",
        },
        "verdict": verdict,
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    json_path = RUN_DIR / "PIE_DUAL_LANE_SYSTEM_PERTURBATION_RECEIPT_v0_1.json"
    md_path = RUN_DIR / "PIE_DUAL_LANE_SYSTEM_PERTURBATION_RECEIPT_v0_1.md"
    write_json(json_path, payload)
    md_path.write_text(
        "# PIE Dual-Lane System Perturbation\n\n"
        f"- Verdict: `{verdict}`\n"
        f"- Source turn: `{turn_id}`\n"
        f"- Baseline coherence: `{baseline['score']}`\n"
        f"- Detected perturbations: `{sum(1 for row in results if row['detected'])}/{len(results)}`\n"
        f"- Integration checks: `{sum(1 for value in integration_checks.values() if value)}/{len(integration_checks)}`\n\n"
        "The change reorganizes the chat/orchestration scale. It reuses the seated core operator and keeps Lane B's additional laws open as carried residue.\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
