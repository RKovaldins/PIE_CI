from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_1.py"
GATE_JSON = PIE_ROOT / "runs" / "cycle_1_pie_v1_1_gate_check_v0_1" / "cycle_1_pie_v1_1_gate_check_v0_1.json"
GATE_TOOL = PIE_ROOT / "tools" / "run_pie_v1_1_cycle_gate_check_v0_1.py"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_epoch_domain_probe_v1_1_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_epoch_domain_probe_v1_1_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_1_CYCLE_1_EPOCH_DOMAIN_PROBE_v0_1.md"


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_1", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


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


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body.rstrip() + "\n", encoding="utf-8")


def count_runtime_payloads(path: Path) -> int:
    if not path.exists():
        return 0
    return len([item for item in path.iterdir() if item.is_file() and item.name.upper() != "README.MD"])


def count_run_artifacts(path: Path) -> int:
    if not path.exists():
        return 0
    return len([item for item in path.rglob("*") if item.is_file()])


def build_receipt() -> dict[str, Any]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV11()
    gate = read_json(GATE_JSON)

    cycle_1_open = bool(gate.get("pie_v1_1_cycle_1_can_open"))
    imported_epoch_close = bool(gate.get("carried_epoch_close"))
    version_promoted = bool(gate.get("version_promoted"))

    ca_payload_count = count_runtime_payloads(PIE_ROOT / "sim" / "ca")
    survey_payload_count = count_runtime_payloads(PIE_ROOT / "sim" / "survey_compare")
    render_payload_count = count_runtime_payloads(PIE_ROOT / "sim" / "renders")
    ca_run_artifact_count = count_run_artifacts(PIE_ROOT / "runs" / "cycle_1_ca_epoch_lane_v0_2")
    if ca_run_artifact_count == 0:
        ca_run_artifact_count = count_run_artifacts(PIE_ROOT / "runs" / "cycle_1_ca_epoch_lane_v0_1")
    unique_operational_surplus = (ca_payload_count > 0 and ca_run_artifact_count > 0) or survey_payload_count > 0 or render_payload_count > 0

    projection_recovers_face = imported_epoch_close and version_promoted
    invariants_ok = cycle_1_open and operator.core_version == "TYPED_OPERATOR_RING_v0_15"
    domain_gate = operator.assume_domain_or_refuse(
        projection_recovers_face=projection_recovers_face,
        invariants_ok=invariants_ok,
        unique_operational_surplus=unique_operational_surplus,
    )

    closure_partition = operator.partition_residue(
        internal_open=(),
        external_pressure=() if domain_gate.status == "PROMOTE_DOMAIN" else ("toy_universe_domain_instantiation",),
        next_seed=(),
    )
    closure = operator.epoch_close(
        partition=closure_partition,
        new_distinction_next=0,
        delta_core=0,
        delta_route=0,
        faithful_transport_ok=True,
    )

    if closure.epoch_close and domain_gate.status == "PROMOTE_DOMAIN":
        verdict = "YES_DOMAIN_ACCEPTED"
        resolved_question = "PIE_v1.1 opens Cycle 1 on top of a carried prior epoch and lawfully accepts toy-universe domain instantiation because the promoted self-interaction core, carried bridge, and nontrivial runtime lanes now coexist."
        next_move = [
            "start the first live PIE_v1.1 cycle iteration",
            "extend the CA lane into multi-epoch recurrence",
            "add survey-compare witness against external sky structure",
        ]
    elif closure.epoch_close and domain_gate.status == "EXTERNAL_RESIDUE":
        verdict = "PARTIAL_YES_NEEDS_OPERATIONAL_SURPLUS"
        resolved_question = "PIE_v1.1 opens Cycle 1 lawfully, but domain promotion remains external because the runtime lanes do not yet carry enough nontrivial operational surplus."
        next_move = [
            "compile a richer CA epoch lane",
            "compile stronger render or survey witnesses",
            "rerun the domain gate after the new payload exists",
        ]
    else:
        verdict = "NO_NOT_YET"
        resolved_question = "PIE_v1.1 remains blocked before lawful toy-universe promotion."
        next_move = [
            "repair the remaining gate blocker",
            "rerun the carried diagnostics",
        ]

    return {
        "schema": "pie_v1_1_cycle_1_epoch_domain_probe_v0_1",
        "core_version": operator.core_version,
        "cycle_1_open": cycle_1_open,
        "imported_epoch_close": imported_epoch_close,
        "version_promoted": version_promoted,
        "projection_recovers_face": projection_recovers_face,
        "invariants_ok": invariants_ok,
        "unique_operational_surplus": unique_operational_surplus,
        "payload_counts": {
            "ca": ca_payload_count,
            "survey_compare": survey_payload_count,
            "renders": render_payload_count,
            "ca_run_artifacts": ca_run_artifact_count,
        },
        "domain_gate": {
            "status": domain_gate.status,
            "reason": domain_gate.reason,
        },
        "closure": {
            "epoch_close": closure.epoch_close,
            "reason": closure.reason,
            "partition": {
                "internal_open": list(closure.partition.internal_open),
                "external_pressure": list(closure.partition.external_pressure),
                "next_seed": list(closure.partition.next_seed),
            },
        },
        "will_it_work_verdict": verdict,
        "resolved_question": resolved_question,
        "next_move": next_move,
    }


def render_md(receipt: dict[str, Any]) -> str:
    return "\n".join([
        "# PIE_V1_1_CYCLE_1_EPOCH_DOMAIN_PROBE_v0_1",
        "",
        r"\[",
        rf"\operatorname{{ProjectionRecoversFace}}={1 if receipt['projection_recovers_face'] else 0},\qquad "
        rf"\operatorname{{InvariantsOK}}={1 if receipt['invariants_ok'] else 0},\qquad "
        rf"\operatorname{{UniqueOperationalSurplus}}={1 if receipt['unique_operational_surplus'] else 0}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{DomainGate}}_{{\rm toy}}=\text{{{receipt['domain_gate']['status']}}}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{WillItWork}}=\text{{{receipt['will_it_work_verdict']}}}",
        r"\]",
        "",
        f"- reason: {receipt['domain_gate']['reason']}",
        f"- resolved_question: {receipt['resolved_question']}",
    ])


def main() -> None:
    load_module(GATE_TOOL, "run_pie_v1_1_cycle_gate_check_v0_1_boot").main()
    receipt = build_receipt()
    write_json(JSON_OUT, receipt)
    write_text(MD_OUT, render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
