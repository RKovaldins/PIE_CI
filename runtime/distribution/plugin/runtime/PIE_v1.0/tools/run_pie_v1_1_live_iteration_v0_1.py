from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_1.py"
CA_TOOL = PIE_ROOT / "sim" / "ca" / "run_carried_residue_epoch_lane_v1_1_v0_1.py"
CA_JSON = PIE_ROOT / "runs" / "cycle_1_ca_epoch_lane_v1_1_v0_1" / "cycle_1_ca_epoch_lane_v1_1_v0_1.json"
GATE_TOOL = PIE_ROOT / "tools" / "run_pie_v1_1_cycle_gate_check_v0_1.py"
DOMAIN_TOOL = PIE_ROOT / "tools" / "run_pie_v1_1_epoch_domain_probe_v0_1.py"
GATE_JSON = PIE_ROOT / "runs" / "cycle_1_pie_v1_1_gate_check_v0_1" / "cycle_1_pie_v1_1_gate_check_v0_1.json"
DOMAIN_JSON = PIE_ROOT / "runs" / "cycle_1_epoch_domain_probe_v1_1_v0_1" / "cycle_1_epoch_domain_probe_v1_1_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_pie_v1_1_live_iteration_0001_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_pie_v1_1_live_iteration_0001_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_1_LIVE_ITERATION_0001_v0_1.md"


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
    gate = read_json(GATE_JSON)
    domain = read_json(DOMAIN_JSON)
    ca = read_json(CA_JSON)

    incident = operator.typed_incident(
        source_condition="version_promotion_after_carried_epoch_close",
        payload_exact="lawful analytic completion seated as governing update object",
        transport_route="cycle_11_epoch_bridge -> PIE_v1.1 gate -> domain promotion -> CA replay",
        witness="PROMOTE_TO_PIE_V1_1 && YES_DOMAIN_ACCEPTED && carried_residue_active",
        residue="",
    )
    host = module.HostState(
        resident_tokens=("analytic_completion", "domain_gate", "carried_residue", "survey_compare"),
        cached_routes=("cycle_11_epoch_bridge", "cycle_gate", "epoch_domain_probe", "ca_lane"),
        blocked_guarantees=(),
    )
    selection = operator.mechanical_event_selection(host, incident)
    no_teleology = operator.no_teleology_holds(selection, dict(selection))

    launch_ready = (
        bool(gate.get("pie_v1_1_cycle_1_can_open"))
        and domain.get("will_it_work_verdict") == "YES_DOMAIN_ACCEPTED"
        and bool(ca.get("carried_residue_active"))
        and no_teleology
    )

    next_seed = (
        "multi_epoch_recurrence_extension",
        "survey_compare_external_witness",
    )
    partition = operator.partition_residue(
        internal_open=(),
        external_pressure=(),
        next_seed=next_seed,
    )

    selected_mean = ca["selected_stats"]["mean"]
    interface_mean = ca["interface_stats"]["mean"]
    reservoir_mean = ca["reservoir_stats"]["mean"]
    q_q_mean = ca["q_q_mean"]
    lambda_eff_mean = ca["lambda_eff_mean"]

    if launch_ready:
        verdict = "ITERATION_0001_LIVE"
        global_state = "Epoch_2 seed imported; PIE_v1.1 Cycle 1 Iteration 0001 active"
        iteration_target = "extend carried-residue CA lane into multi-epoch recurrence while keeping survey-compare witness live"
        resolved_statement = "The first live PIE_v1.1 iteration is now open on a real carried CA replay lane rather than on a bookkeeping stub."
    else:
        verdict = "ITERATION_0001_BLOCKED"
        global_state = "promotion launched but live iteration not yet lawful"
        iteration_target = "repair blocked launch condition"
        resolved_statement = "The promoted framework exists, but the first live iteration is not yet lawful."

    return {
        "schema": "pie_v1_1_live_iteration_v0_1",
        "core_version": operator.core_version,
        "cycle_local": 1,
        "iteration_local": 1,
        "global_state": global_state,
        "launch_ready": launch_ready,
        "verdict": verdict,
        "typed_incident": incident.__dict__,
        "selection": selection,
        "no_teleology": no_teleology,
        "carried_epoch_close": gate["carried_epoch_close"],
        "domain_gate_status": domain["domain_gate"]["status"],
        "ca_lane": {
            "selected_mean": selected_mean,
            "interface_mean": interface_mean,
            "reservoir_mean": reservoir_mean,
            "q_q_mean": q_q_mean,
            "lambda_eff_mean": lambda_eff_mean,
            "panel_png": ca["exports"]["panel_png"],
            "gif": ca["exports"]["gif"],
            "render_packet": ca["exports"]["main_render_packet"]["packet_root"],
        },
        "residue_partition": {
            "internal_open": list(partition.internal_open),
            "external_pressure": list(partition.external_pressure),
            "next_seed": list(partition.next_seed),
        },
        "iteration_target": iteration_target,
        "next_move": domain["next_move"],
        "resolved_statement": resolved_statement,
        "sources": {
            "gate": str(GATE_JSON),
            "domain": str(DOMAIN_JSON),
            "ca": str(CA_JSON),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    ca = receipt["ca_lane"]
    return "\n".join([
        "# PIE_V1_1_LIVE_ITERATION_0001_v0_1",
        "",
        r"\[",
        rf"\operatorname{{SelMean}}={ca['selected_mean']:.6f},\qquad \operatorname{{IfaceMean}}={ca['interface_mean']:.6f},\qquad \operatorname{{ResMean}}={ca['reservoir_mean']:.6f}",
        r"\]",
        "",
        r"\[",
        rf"q_Q^{{(1)}}={ca['q_q_mean']:.6f},\qquad \Lambda_{{\rm eff}}^{{(1)}}={ca['lambda_eff_mean']:.6f}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{LaunchReady}}={1 if receipt['launch_ready'] else 0},\qquad \operatorname{{NoTele}}={1 if receipt['no_teleology'] else 0},\qquad \operatorname{{Verdict}}=\text{{{receipt['verdict']}}}",
        r"\]",
        "",
        f"- global_state: {receipt['global_state']}",
        f"- iteration_target: {receipt['iteration_target']}",
        f"- panel_png: `{ca['panel_png']}`",
        f"- gif: `{ca['gif']}`",
        f"- render_packet: `{ca['render_packet']}`",
        f"- resolved_statement: {receipt['resolved_statement']}",
    ])


def main() -> None:
    load_module(CA_TOOL, "run_carried_residue_epoch_lane_v1_1_boot").main()
    load_module(GATE_TOOL, "run_pie_v1_1_cycle_gate_boot").main()
    load_module(DOMAIN_TOOL, "run_pie_v1_1_domain_probe_boot").main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
