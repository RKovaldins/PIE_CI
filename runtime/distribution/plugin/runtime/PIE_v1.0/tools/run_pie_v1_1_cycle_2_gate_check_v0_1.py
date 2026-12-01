from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_1.py"
CYCLE1_GATE_TOOL = PIE_ROOT / "tools" / "run_pie_v1_1_cycle_gate_check_v0_1.py"
CYCLE1_GATE_JSON = PIE_ROOT / "runs" / "cycle_1_pie_v1_1_gate_check_v0_1" / "cycle_1_pie_v1_1_gate_check_v0_1.json"
DOMAIN_TOOL = PIE_ROOT / "tools" / "run_pie_v1_1_epoch_domain_probe_v0_1.py"
DOMAIN_JSON = PIE_ROOT / "runs" / "cycle_1_epoch_domain_probe_v1_1_v0_1" / "cycle_1_epoch_domain_probe_v1_1_v0_1.json"
LIVE_TOOL = PIE_ROOT / "tools" / "run_pie_v1_1_live_iteration_v0_2.py"
LIVE_JSON = PIE_ROOT / "runs" / "cycle_1_pie_v1_1_live_iteration_0002_v0_1" / "cycle_1_pie_v1_1_live_iteration_0002_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "cycle_2_pie_v1_1_gate_check_v0_1"
JSON_OUT = OUT_DIR / "cycle_2_pie_v1_1_gate_check_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_1_CYCLE_2_GATE_CHECK_v0_1.md"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_1", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_receipt() -> dict[str, Any]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV11()
    cycle1_gate = read_json(CYCLE1_GATE_JSON)
    domain = read_json(DOMAIN_JSON)
    live = read_json(LIVE_JSON)

    partition = operator.partition_residue(
        internal_open=live.get("residue_partition", {}).get("internal_open", ()),
        external_pressure=live.get("residue_partition", {}).get("external_pressure", ()),
        next_seed=live.get("residue_partition", {}).get("next_seed", ()),
    )
    faithful_transport_ok = bool(live.get("no_teleology")) and bool(live.get("survey_witness_live"))
    cycle1_closure = operator.epoch_close(
        partition=partition,
        new_distinction_next=0,
        delta_core=0,
        delta_route=0,
        faithful_transport_ok=faithful_transport_ok,
    )

    cycle1_open = bool(cycle1_gate.get("pie_v1_1_cycle_1_can_open"))
    domain_accepted = (
        domain.get("will_it_work_verdict") == "YES_DOMAIN_ACCEPTED"
        and domain.get("domain_gate", {}).get("status") == "PROMOTE_DOMAIN"
    )
    live_ready = bool(live.get("launch_ready")) and live.get("verdict") == "ITERATION_0002_LIVE"
    cycle1_can_close = cycle1_open and domain_accepted and live_ready and cycle1_closure.epoch_close
    cycle2_seed_is_external = bool(partition.external_pressure)
    cycle2_can_open = cycle1_can_close and cycle2_seed_is_external

    if cycle2_can_open:
        verdict = "PIE_V1_1_CYCLE_2_OPEN"
        ask_class = "external_physical_pressure_justification"
        global_state = "Epoch_2 seed imported; PIE_v1.1 Cycle 2 open"
        reason = (
            "Cycle 1 bootstrap/domain seating closed lawfully; the remaining residue is external survey/sky-structure "
            "pressure, so it seeds Cycle 2 instead of blocking closure."
        )
        resolved_statement = (
            "PIE_v1.1 has now advanced beyond bootstrap work. Local Cycle 2 is the external physical "
            "pressure/justification lane."
        )
        next_move = [
            "compare representative epoch against direct sky structure",
            "compare recurrence family against survey topology",
            "add anomaly pressure onto the recurrence family under the live survey witness",
        ]
    else:
        verdict = "PIE_V1_1_CYCLE_2_BLOCKED"
        ask_class = "continue_cycle_1"
        global_state = "PIE_v1.1 remains in local Cycle 1"
        reason = cycle1_closure.reason
        resolved_statement = "Cycle 1 has not yet closed lawfully, so the external-justification lane cannot open."
        next_move = [
            "repair the remaining Cycle 1 blocker",
            "rerun the live iteration",
            "re-evaluate cycle closure",
        ]

    return {
        "schema": "pie_v1_1_cycle_2_gate_check_v0_1",
        "core_version": operator.core_version,
        "cycle_1_open": cycle1_open,
        "domain_accepted": domain_accepted,
        "live_ready": live_ready,
        "faithful_transport_ok": faithful_transport_ok,
        "cycle_1_closure": {
            "epoch_close": cycle1_closure.epoch_close,
            "reason": cycle1_closure.reason,
            "partition": {
                "internal_open": list(cycle1_closure.partition.internal_open),
                "external_pressure": list(cycle1_closure.partition.external_pressure),
                "next_seed": list(cycle1_closure.partition.next_seed),
            },
        },
        "cycle_1_can_close": cycle1_can_close,
        "cycle_2_seed_is_external": cycle2_seed_is_external,
        "cycle_2_can_open": cycle2_can_open,
        "cycle_2_ask_class": ask_class,
        "representative_epoch": live.get("representative_epoch"),
        "placement_status": live.get("placement_status"),
        "placement_loss": live.get("placement_loss"),
        "verdict": verdict,
        "global_state": global_state,
        "reason": reason,
        "resolved_statement": resolved_statement,
        "next_move": next_move,
        "sources": {
            "cycle1_gate": str(CYCLE1_GATE_JSON),
            "domain_probe": str(DOMAIN_JSON),
            "live_iteration": str(LIVE_JSON),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    internal_open = receipt["cycle_1_closure"]["partition"]["internal_open"]
    external_pressure = receipt["cycle_1_closure"]["partition"]["external_pressure"]
    next_seed = receipt["cycle_1_closure"]["partition"]["next_seed"]
    return "\n".join(
        [
            "# PIE_V1_1_CYCLE_2_GATE_CHECK_v0_1",
            "",
            r"\[",
            rf"\operatorname{{Cycle1Close}}={1 if receipt['cycle_1_can_close'] else 0},\qquad "
            rf"\operatorname{{Cycle2Open}}={1 if receipt['cycle_2_can_open'] else 0},\qquad "
            rf"\operatorname{{FaithfulTransport}}={1 if receipt['faithful_transport_ok'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\mathcal R_{{\rm int}}={internal_open},\qquad \mathcal R_{{\rm ext}}={external_pressure}",
            r"\]",
            "",
            r"\[",
            rf"\mathcal S_{{\rm next}}={next_seed},\qquad \operatorname{{Ask}}_{{\rm Cycle2}}=\text{{{receipt['cycle_2_ask_class']}}}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{PIE}}_{{v1.1,\,Cycle2}}=\text{{{receipt['verdict']}}}",
            r"\]",
            "",
            f"- global_state: {receipt['global_state']}",
            f"- reason: {receipt['reason']}",
            f"- resolved_statement: {receipt['resolved_statement']}",
        ]
    )


def main() -> None:
    load_module(CYCLE1_GATE_TOOL, "run_pie_v1_1_cycle_gate_check_v0_1_boot").main()
    load_module(DOMAIN_TOOL, "run_pie_v1_1_epoch_domain_probe_v0_1_boot").main()
    load_module(LIVE_TOOL, "run_pie_v1_1_live_iteration_v0_2_boot").main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
