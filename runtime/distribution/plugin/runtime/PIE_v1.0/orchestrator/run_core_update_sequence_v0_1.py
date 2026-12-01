from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "core_update_sequence_v0_1"
JSON_OUT = RUN_DIR / "core_update_sequence_v0_1.json"
MD_OUT = RUN_DIR / "CORE_UPDATE_SEQUENCE_v0_1.md"

PACKET_TOOL = PIE_ROOT / "tools" / "compile_description_action_law_core_update_package_v0_1.py"
AUDIT_TOOL = PIE_ROOT / "tools" / "run_description_action_law_core_update_audit_v0_1.py"
PACKET_JSON = (
    PIE_ROOT
    / "candidates"
    / "description_action_law_core_update_package_v0_1"
    / "description_action_law_core_update_package_v0_1.json"
)
AUDIT_JSON = (
    PIE_ROOT
    / "runs"
    / "description_action_law_core_update_audit_v0_1"
    / "description_action_law_core_update_audit_v0_1.json"
)
PERTURBATION_JSON = (
    PIE_ROOT
    / "EPOCH 6"
    / "runs"
    / "epoch_6_residue_mobility_perturbation_v0_1"
    / "epoch_6_residue_mobility_perturbation_v0_1.json"
)


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_receipt() -> dict[str, Any]:
    packet = load_json(PACKET_JSON)
    audit = load_json(AUDIT_JSON)
    perturbation = load_json(PERTURBATION_JSON) if PERTURBATION_JSON.exists() else None

    sequence = [
        {
            "step": "freeze_parent",
            "read": "use seated source receipts without rewriting parent truth by narration",
        },
        {
            "step": "force_residue",
            "read": "scrub semantic labels until description, action/field, and law separate into live seats",
        },
        {
            "step": "compile_minimal_change",
            "read": "submit one typed packet instead of inventing another engine",
        },
        {
            "step": "self_audit",
            "read": "require all seat, coupling, and source checks to close",
        },
        {
            "step": "recoverable_promotion",
            "read": "accept only if the stack stays non-collapsed and source-anchored",
        },
    ]

    perturbation_read = None
    if perturbation is not None:
        perturbation_read = {
            "event_name": perturbation["perturbation_event"]["name"],
            "event_claim": perturbation["perturbation_event"]["event_claim"],
            "verdict": perturbation["verdict"],
        }

    return {
        "schema": "pie_core_update_sequence_v0_1",
        "date": str(date.today()),
        "packet_path": str(PACKET_JSON),
        "audit_path": str(AUDIT_JSON),
        "perturbation_path": str(PERTURBATION_JSON),
        "sequence": sequence,
        "candidate_name": packet["candidate_name"],
        "audit_verdict": audit["verdict"],
        "audit_reason": audit["reason"],
        "response_profile": audit["response_profile"],
        "promotion_read": "description -> action/field -> laws is now seated as a core-update stack candidate",
        "perturbation_read": perturbation_read,
        "verdict": "CORE_UPDATE_SEQUENCE_SEATED"
        if audit["verdict"] == "CORE_UPDATE_STACK_PASS"
        else "CORE_UPDATE_SEQUENCE_BLOCKED",
    }


def render_md(receipt: dict[str, Any]) -> str:
    rp = receipt["response_profile"]
    lines = [
        "# CORE_UPDATE_SEQUENCE_v0_1",
        "",
        r"\[",
        r"\text{frozen parent}\to\text{forcing residue}\to\text{minimal lawful change}\to\text{self-audit}\to\text{recoverable promotion}",
        r"\]",
        "",
        r"\[",
        r"\text{description}\to\text{action/field}\to\text{laws}",
        r"\]",
        "",
        r"\[",
        rf"s_{{\rm desc}}={rp['description']:.3f},\quad s_{{\rm act}}={rp['action']:.3f},\quad s_{{\rm law}}={rp['law']:.3f},\quad s_{{\rm coup}}={rp['coupling']:.3f},\quad s_{{\rm src}}={rp['sources']:.3f}",
        r"\]",
        "",
        f"- verdict: {receipt['verdict']}",
        f"- audit_verdict: {receipt['audit_verdict']}",
        f"- audit_reason: {receipt['audit_reason']}",
    ]
    if receipt["perturbation_read"] is not None:
        lines.extend(
            [
                f"- perturbation_event: {receipt['perturbation_read']['event_name']}",
                f"- perturbation_claim: {receipt['perturbation_read']['event_claim']}",
                f"- perturbation_verdict: {receipt['perturbation_read']['verdict']}",
            ]
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    load_module(PACKET_TOOL, "compile_description_action_law_core_update_package_v0_1_boot_seq").main()
    load_module(AUDIT_TOOL, "run_description_action_law_core_update_audit_v0_1_boot_seq").main()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    write_json(JSON_OUT, receipt)
    write_text(MD_OUT, render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
