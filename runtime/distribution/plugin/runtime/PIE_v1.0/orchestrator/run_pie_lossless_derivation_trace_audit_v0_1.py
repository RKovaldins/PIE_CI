from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
TRACE_MODULE_PATH = PIE_ROOT / "orchestrator" / "run_pie_lossless_derivation_trace_v0_1.py"
TURN_DIR = PIE_ROOT / "runs" / "tamagotchi_chat_loop_v0_1" / "turns"
RUN_DIR = PIE_ROOT / "runs" / "pie_lossless_derivation_trace_audit_v0_1"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TRACE = load_module(TRACE_MODULE_PATH, "pie_lossless_derivation_trace_audit_target_v0_1")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def latest_traced_turn() -> tuple[Path, dict[str, Any]]:
    candidates = sorted(TURN_DIR.glob("turn_*.json"), reverse=True)
    for path in candidates:
        payload = read_json(path)
        if payload.get("derivation_trace"):
            return path, payload
    raise FileNotFoundError("No traced turn receipt exists")


def completed_fixture() -> tuple[dict[str, Any], dict[str, Any]]:
    loop = {
        "demand_theory_cycle": {
            "project": {"closure": "CLOSED_EXACT", "finding": "fixture route closed"},
            "close": {"governor_stage": "ACCEPTED"},
        },
        "demand_harness_receipt": {
            "governor_stage": "ACCEPTED",
            "failure_reintegrate_receipt": {},
            "theorem_1_guard": {"unseated_domain_fields": []},
        },
        "demand_actuation_receipt": {"execution": {"unseated_fields": []}},
        "stop_reason": "closed_exact",
    }
    loop["final_theory_cycle"] = loop["demand_theory_cycle"]
    loop["final_harness_receipt"] = loop["demand_harness_receipt"]
    loop["final_actuation_receipt"] = loop["demand_actuation_receipt"]
    dual = {
        "lane_b": {"survivors": ["fixture"]},
        "hessian_collision": {
            "status": "ADMITTED",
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
        },
        "compiled_successor": {"status": "COMPILED"},
    }
    return loop, dual


def main() -> int:
    turn_path, turn = latest_traced_turn()
    trace_ref = turn["derivation_trace"]
    trace_path = Path(trace_ref["receipt_path"])
    trace = read_json(trace_path)
    trace_blob = trace_path.read_bytes()
    passes = trace.get("passes") or []
    checks = {
        "turn_links_trace": trace.get("turn_id") == turn.get("turn_id"),
        "trace_hash_matches_turn": hashlib.sha256(trace_blob).hexdigest() == trace_ref.get("receipt_sha256"),
        "input_exact": trace.get("input", {}).get("text") == turn.get("input_text"),
        "route_stream_complete": bool(passes) and trace.get("completeness", {}).get("all_pass_streams_present") is True,
        "all_raw_receipt_families_present": all(
            set((row.get("raw_receipts") or {}).keys())
            == {"translation", "harness", "actuation", "active_follow_on", "theory_cycle"}
            for row in passes
        ),
        "all_raw_receipt_hashes_match": all(
            TRACE.json_hash(row.get("raw_receipts") or {}) == row.get("raw_receipts_hash")
            for row in passes
        ),
        "real_turn_classified": trace.get("terminal", {}).get("classification")
        in {"COMPLETED_DERIVATION", "PRECISELY_LOCATED_OPEN_HOLE", "BLOCKED_WITH_EXACT_CAUSE"},
        "open_turn_has_exact_hole": trace.get("terminal", {}).get("classification") == "COMPLETED_DERIVATION"
        or bool(trace.get("terminal", {}).get("minimal_open_hole")),
        "dual_lane_full_receipt_present": bool(trace.get("dual_lane_collision")),
        "dependencies_indexed": "dependency_and_descendant_index" in trace,
        "explicit_rejections_indexed": "explicit_rejections" in trace,
    }
    fixture_loop, fixture_dual = completed_fixture()
    fixture_terminal = TRACE.terminal_state(fixture_loop, fixture_dual)
    checks["completed_fixture_closes"] = fixture_terminal.get("classification") == "COMPLETED_DERIVATION"
    checks["completed_fixture_has_no_hole"] = fixture_terminal.get("minimal_open_hole") is None
    passed = all(checks.values())
    payload = {
        "schema": "pie_lossless_derivation_trace_audit_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_turn_path": str(turn_path),
        "source_trace_path": str(trace_path),
        "source_terminal": trace.get("terminal"),
        "checks": checks,
        "passed": passed,
        "verdict": "CLOSED_EXACT" if passed else "TRACE_AUDIT_FAILED",
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    output_path = RUN_DIR / "PIE_LOSSLESS_DERIVATION_TRACE_AUDIT_v0_1.json"
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
