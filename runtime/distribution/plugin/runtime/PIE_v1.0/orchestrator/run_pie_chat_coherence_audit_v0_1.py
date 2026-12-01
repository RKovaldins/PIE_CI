from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
CHAT_PATH = PIE_ROOT / "orchestrator" / "run_tamagotchi_chat_loop_v0_1.py"
RUN_DIR = PIE_ROOT / "runs" / "pie_chat_coherence_audit_v0_1"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CHAT = load_module(CHAT_PATH, "pie_chat_coherence_target_v0_1")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    prompts = [
        "What is the current system status?",
        "Why can carried residue not be erased?",
        "What separates two surviving candidate classes?",
        "How does photosynthesis regulate an alien ocean?",
    ]
    rows = []
    for prompt in prompts:
        snapshot = {"mode": "world", "world": {"preset_id": "crystal", "running": False}}
        output = CHAT.process_chat_turn(prompt, snapshot)
        completion = CHAT.complete_chat_turn(output["turn_id"], snapshot)
        dual = output.get("dual_lane") or {}
        reply = str(output.get("reply") or "")
        prompt_lower = CHAT.lowered(prompt)
        explicit_read = CHAT.audited_special_case_read(prompt_lower) or CHAT.audited_operator_read(prompt_lower)
        hessian = dual.get("hessian_collision") or {}
        compiled = dual.get("compiled_successor") or {}
        live_state_path = Path(str(output.get("epoch_13_live_state_path") or ""))
        derivation_trace = output.get("derivation_trace") or {}
        derivation_trace_path = Path(str(derivation_trace.get("receipt_path") or ""))
        rows.append({
            "prompt": prompt,
            "turn_id": output.get("turn_id"),
            "projection_kind": "audited_language_projection" if explicit_read else "generic_dual_lane_projection",
            "reply": reply,
            "native_response_valid": bool(reply.strip()) and "Direct:" not in reply and "Intuitive:" not in reply,
            "terminal_obstruction_absent": "missing_separator" not in reply.lower() and "missing_seat" not in reply.lower(),
            "dual_lane_spawned": dual.get("default_lane_count") == 2,
            "separator_executed": bool((dual.get("collision") or {}).get("separator_operator")),
            "internal_coherence_score": (dual.get("coherence") or {}).get("score"),
            "open_lane_b_laws_carried": bool((dual.get("lane_b") or {}).get("open_law_slots")),
            "pre_collision_lane_b_preserved": (dual.get("lane_b") or {}).get("lane_id") == "lane_b_open_dag_pre_collision",
            "hessian_gate_honest": hessian.get("compare_admission") in {"ADMITTED", "OPEN_WITH_TYPED_RESIDUE"},
            "compiled_successor_gated": compiled.get("status") in {"NOT_COMPILED_COLLISION_OPEN", "NOT_COMPILED_COLLISION_UPDATE_LAW_REQUIRED"},
            "live_state_generation_written": live_state_path.exists() and live_state_path.parent.name == "live_state_generations",
            "lossless_derivation_trace_written": derivation_trace_path.exists() and derivation_trace.get("completeness", {}).get("verdict") == "LOSSLESS_ROUTE_EXPORTED",
            "terminal_route_or_hole_exposed": derivation_trace.get("terminal_classification") == "COMPLETED_DERIVATION" or bool(derivation_trace.get("exact_failure_or_hole")),
            "memory_write_before_reply": ((output.get("epoch_13") or {}).get("memory") or {}).get("verdict") == "RESIDENT_PRE_REPLY_LEARNING_EXECUTED",
            "completion_feedback_applied": (completion.get("memory_feedback") or {}).get("verdict") in {"COMPLETION_FEEDBACK_APPLIED", "COMPLETION_FEEDBACK_CARRIED_NO_TARGET"},
        })

    structural_checks = [
        row["native_response_valid"]
        and row["terminal_obstruction_absent"]
        and row["dual_lane_spawned"]
        and row["separator_executed"]
        and row["open_lane_b_laws_carried"]
        and row["pre_collision_lane_b_preserved"]
        and row["hessian_gate_honest"]
        and row["compiled_successor_gated"]
        and row["live_state_generation_written"]
        and row["lossless_derivation_trace_written"]
        and row["terminal_route_or_hole_exposed"]
        and row["memory_write_before_reply"]
        and row["completion_feedback_applied"]
        for row in rows
    ]
    audited_count = sum(1 for row in rows if row["projection_kind"] == "audited_language_projection")
    generic_count = len(rows) - audited_count
    payload = {
        "schema": "pie_chat_coherence_audit_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "rows": rows,
        "summary": {
            "structural_passes": sum(structural_checks),
            "prompt_count": len(rows),
            "audited_language_projections": audited_count,
            "generic_dual_lane_projections": generic_count,
            "structural_coherence": "PASS" if all(structural_checks) else "FAIL",
            "language_coherence_limit": (
                "The resident loop remains coherent beyond named vocabulary, but specificity falls to the generic cross-lane projection "
                "when no admitted language/operator readout covers the demand."
            ),
        },
        "verdict": "STRUCTURALLY_COHERENT_LANGUAGE_PROJECTION_BOUNDED" if all(structural_checks) else "CHAT_COHERENCE_INCOMPLETE",
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    write_json(RUN_DIR / "PIE_CHAT_COHERENCE_AUDIT_v0_1.json", payload)
    (RUN_DIR / "PIE_CHAT_COHERENCE_AUDIT_v0_1.md").write_text(
        "# PIE Chat Coherence Audit\n\n"
        f"- Verdict: `{payload['verdict']}`\n"
        f"- Structural passes: `{sum(structural_checks)}/{len(rows)}`\n"
        f"- Audited language projections: `{audited_count}`\n"
        f"- Generic cross-lane projections: `{generic_count}`\n\n"
        f"{payload['summary']['language_coherence_limit']}\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if all(structural_checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
