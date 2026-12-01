from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
IDENTITY_JSON = PIE_ROOT / "runs" / "cycle_1_identity_boundary_check_v0_2" / "cycle_1_identity_boundary_check_v0_2.json"
AUDIT_JSON = PIE_ROOT / "runs" / "update_law_self_audit_v0_5" / "update_law_self_audit_v0_5.json"
BRIDGE_JSON = PIE_ROOT / "runs" / "cycle_11_epoch_bridge_v0_5" / "cycle_11_epoch_bridge_v0_5.json"
AUDIT_TOOL = PIE_ROOT / "tools" / "run_update_law_self_audit_v0_5.py"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_pie_v1_1_gate_check_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_pie_v1_1_gate_check_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_1_CYCLE_GATE_CHECK_v0_1.md"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_receipt() -> dict[str, Any]:
    identity = read_json(IDENTITY_JSON)
    audit = read_json(AUDIT_JSON)
    bridge = read_json(BRIDGE_JSON)

    blocking_frontiers = list(bridge.get("blocking_frontiers", []))
    carried_epoch_close = bool(bridge.get("cycle_12_can_open")) and bool(bridge.get("pie_v1_0_cycle_1_can_open")) and not blocking_frontiers
    version_promoted = identity["verdict"] == "PROMOTE_TO_PIE_V1_1"
    self_audit_ready = audit["verdict"] == "PROMOTE_VERSION_INTERNAL"
    pie_v1_1_cycle_1_can_open = carried_epoch_close and version_promoted and self_audit_ready

    if pie_v1_1_cycle_1_can_open:
        verdict = "PIE_V1_1_CYCLE_1_OPEN"
        global_state = "Epoch_2 seed imported; PIE_v1.1 Cycle 1 open"
        reason = "The Cycle 1 label is local to the promoted framework. It imports the already-closed prior epoch rather than rolling global state backward."
        next_move = [
            "run the PIE_v1.1 domain probe",
            "start the first live iteration under the promoted operator",
        ]
    else:
        verdict = "PIE_V1_1_GATE_BLOCKED"
        global_state = "promotion incomplete"
        reason = "Either the prior epoch bridge was not carried, the identity promotion failed, or the promoted self-audit did not pass."
        next_move = [
            "repair the blocked promotion component",
            "rerun the carried diagnostics",
        ]

    return {
        "schema": "pie_v1_1_cycle_gate_check_v0_1",
        "carried_epoch_close": carried_epoch_close,
        "blocking_frontiers": blocking_frontiers,
        "version_promoted": version_promoted,
        "self_audit_ready": self_audit_ready,
        "pie_v1_1_cycle_1_can_open": pie_v1_1_cycle_1_can_open,
        "verdict": verdict,
        "global_state": global_state,
        "reason": reason,
        "next_move": next_move,
    }


def render_md(receipt: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# PIE_V1_1_CYCLE_GATE_CHECK_v0_1",
            "",
            r"\[",
            rf"\operatorname{{EpochCarry}}={1 if receipt['carried_epoch_close'] else 0},\qquad \operatorname{{PromoteV11}}={1 if receipt['version_promoted'] else 0},\qquad \operatorname{{SelfAuditReady}}={1 if receipt['self_audit_ready'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{PIE}}_{{v1.1,\,Cycle1}}=\text{{{receipt['verdict']}}}",
            r"\]",
            "",
            f"- global_state: {receipt['global_state']}",
            f"- reason: {receipt['reason']}",
        ]
    )


def main() -> None:
    load_module(AUDIT_TOOL, "run_update_law_self_audit_v0_5_boot").main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
