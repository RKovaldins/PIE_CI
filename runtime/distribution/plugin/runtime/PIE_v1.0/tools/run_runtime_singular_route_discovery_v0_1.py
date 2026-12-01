from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PIE_ROOT = ROOT / "PIE_v1.0"
INPUT_ROOT = PIE_ROOT / "runs" / "epoch_5_second_phase_runtime_update_v0_6" / "root_self_check_runtime_v0_6.json"
INPUT_SUMMARY = PIE_ROOT / "runs" / "epoch_5_second_phase_runtime_update_v0_6" / "epoch_5_second_phase_runtime_update_v0_6.json"

OUT_DIR = PIE_ROOT / "runs" / "runtime_singular_route_discovery_v0_1"
SUMMARY_JSON = OUT_DIR / "runtime_singular_route_discovery_v0_1.json"
SUMMARY_MD = OUT_DIR / "RUNTIME_SINGULAR_ROUTE_DISCOVERY_v0_1.md"
EPOCH_MIRROR = PIE_ROOT / "EPOCH 5" / "runs" / OUT_DIR.name


ROUTE_REGISTRY: dict[str, dict[str, str]] = {
    "NoPrivateCheatingOK": {
        "leakage_axis": r"\beta_k",
        "common_parent": "ancestral_identifiability",
        "question": r"\text{Where is the information producing the apparent parent recovery actually located?}",
    },
    "SelfAuditRecoveryOK": {
        "leakage_axis": r"\operatorname{RecoverParent}\text{/receipts}",
        "common_parent": "ancestral_identifiability",
        "question": r"\text{Where is the information producing the apparent parent recovery actually located?}",
    },
}


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any] | list[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        "# RUNTIME_SINGULAR_ROUTE_DISCOVERY_v0_1",
        "",
        r"\[",
        summary["route_equation"],
        r"\]",
        "",
        f"- open_gates: {', '.join(summary['open_gates'])}",
        f"- singular_route_found: {summary['singular_route_found']}",
        f"- common_parent: {summary['selected_route']['common_parent'] if summary['selected_route'] else 'none'}",
    ]
    return "\n".join(lines)


def main() -> None:
    root = read_json(INPUT_ROOT)
    runtime = read_json(INPUT_SUMMARY)
    gate_status = root["runtime_gate_status"]
    open_gates = [name for name, value in gate_status.items() if value is False and name in ROUTE_REGISTRY]
    route_candidates = [
        {
            "gate": gate,
            **ROUTE_REGISTRY[gate],
        }
        for gate in open_gates
    ]
    parent_names = sorted({item["common_parent"] for item in route_candidates})
    singular_route_found = len(parent_names) == 1 and len(route_candidates) > 1

    selected_route = None
    if singular_route_found:
        selected_route = {
            "common_parent": parent_names[0],
            "question": route_candidates[0]["question"],
            "gates": open_gates,
            "leakage_axes": [item["leakage_axis"] for item in route_candidates],
            "recommended_audit": r"\operatorname{AncestralIdentifiabilityOK}=([\widehat C_A]=[\widehat C_B])\land \operatorname{HeldOutReplayOK}\land \operatorname{BranchBudgetOK}\land \operatorname{ActualDeleteControlOK}",
        }

    summary = {
        "schema": "runtime_singular_route_discovery_v0_1",
        "input_root_self_check_path": str(INPUT_ROOT),
        "input_runtime_summary_path": str(INPUT_SUMMARY),
        "input_runtime_turn": runtime["runtime_turn"],
        "open_gates": open_gates,
        "route_candidates": route_candidates,
        "singular_route_found": singular_route_found,
        "selected_route": selected_route,
        "route_equation": (
            r"\text{anti-ad-hoc proof}-\text{self-audit independence}=\text{blinded parent-information localization}"
            if singular_route_found
            else r"\text{no singular route found}"
        ),
        "verdict": (
            "SINGULAR_ROUTE_DISCOVERED"
            if singular_route_found
            else "ROUTE_SET_REMAINS_MULTIVALUED"
        ),
        "next_pressure": (
            ["run the recommended blinded identifiability audit on the discovered route"]
            if singular_route_found
            else ["keep gates separated until a common parent is evidenced"]
        ),
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_json(SUMMARY_JSON, summary)
    write_text(SUMMARY_MD, render_summary_md(summary))

    if EPOCH_MIRROR.exists():
        shutil.rmtree(EPOCH_MIRROR)
    shutil.copytree(OUT_DIR, EPOCH_MIRROR)


if __name__ == "__main__":
    main()
