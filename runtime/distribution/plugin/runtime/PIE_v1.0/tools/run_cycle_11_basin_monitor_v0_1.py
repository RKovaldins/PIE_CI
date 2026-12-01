from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PIE_ROOT = ROOT / "PIE_v1.0"
AUTOMATED = ROOT / "automated"

SELFDIAG_TOOL = PIE_ROOT / "tools" / "cycle_11_self_diagnostic_closure_check_v0_1.py"
SELFDIAG_JSON = AUTOMATED / "remake and continue_newer" / "100_cycle_11" / "95_runtime" / "cycle_11_v012_self_diagnostic_closure_check_v0_1" / "cycle_11_v012_self_diagnostic_closure_check_v0_1.json"
AUDIT_JSON = PIE_ROOT / "runs" / "update_law_self_audit_v0_5" / "update_law_self_audit_v0_5.json"
IDENTITY_JSON = PIE_ROOT / "runs" / "cycle_1_identity_boundary_check_v0_2" / "cycle_1_identity_boundary_check_v0_2.json"
# Hand-seated bridge face. There is no running epoch cycle to read from, so the
# question is supplied directly at the bridge input; every boolean and frontier
# in it was read or executed, none inferred. The receipt records the swap.
BRIDGE_JSON = PIE_ROOT / "runs" / "tamagotchi_core_wiring_bridge_v0_1" / "tamagotchi_core_wiring_bridge_v0_1.json"
CYCLE2_GATE_TOOL = PIE_ROOT / "tools" / "run_pie_v1_1_cycle_2_gate_check_v0_1.py"
CYCLE2_JSON = PIE_ROOT / "runs" / "cycle_2_pie_v1_1_gate_check_v0_1" / "cycle_2_pie_v1_1_gate_check_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "cycle_11_basin_monitor_v0_1"
JSON_OUT = OUT_DIR / "cycle_11_basin_monitor_v0_1.json"
MD_OUT = OUT_DIR / "CYCLE_11_BASIN_MONITOR_v0_1.md"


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


def ratio_count(flags: dict[str, bool]) -> dict[str, Any]:
    total = len(flags)
    count = sum(1 for value in flags.values() if value)
    score = (count / total) if total else 0.0
    return {
        "count": count,
        "total": total,
        "score": score,
        "flags": flags,
    }


def phase_totals(*phase_packets: dict[str, Any]) -> dict[str, Any]:
    count = sum(int(packet["count"]) for packet in phase_packets)
    total = sum(int(packet["total"]) for packet in phase_packets)
    score = (count / total) if total else 0.0
    return {
        "count": count,
        "total": total,
        "score": score,
    }


def build_receipt() -> dict[str, Any]:
    selfdiag = read_json(SELFDIAG_JSON)
    audit = read_json(AUDIT_JSON)
    identity = read_json(IDENTITY_JSON)
    bridge = read_json(BRIDGE_JSON)
    cycle2 = read_json(CYCLE2_JSON)

    entry_phase = ratio_count(
        {
            "misunderstanding": bool(selfdiag["core_markers"]["misunderstanding"]),
            "faith_transport": bool(selfdiag["core_markers"]["faith_transport"]),
            "residue_partition": bool(selfdiag["core_markers"]["residue_partition"]),
            "epoch_close_symbol": bool(selfdiag["core_markers"]["epoch_close"]),
        }
    )

    support_phase = ratio_count(
        {
            "constitutive_bookkeeping_support": bool(audit["tests"]["constitutive_bookkeeping_support"]),
            "carried_residue_support": bool(audit["tests"]["carried_residue_support"]),
            "causal_face_recovery_support": bool(audit["tests"]["causal_face_recovery_support"]),
            "project_update_shape_support": bool(audit["tests"]["project_update_shape_support"]),
            "h0_cross_domain_support": bool(audit["tests"]["h0_cross_domain_support"]),
            "s8_cross_domain_support": bool(audit["tests"]["s8_cross_domain_support"]),
            "baryon_cross_domain_support": bool(audit["tests"]["baryon_cross_domain_support"]),
            "constants_crosslane_support": bool(audit["tests"]["constants_crosslane_support"]),
            "cross_domain_defect_support": bool(audit["tests"]["cross_domain_defect_support"]),
            "remaining_cross_domain_pressures_zero": int(audit["tests"]["remaining_cross_domain_pressures"]) == 0,
        }
    )

    introspection_phase = ratio_count(
        {
            "typed_incident_intake_present": bool(identity["predicates"]["typed_incident_intake_present"]),
            "host_selection_present": bool(identity["predicates"]["host_selection_present"]),
            "no_teleology_present": bool(identity["predicates"]["no_teleology_present"]),
            "stationary_branch_present": bool(identity["predicates"]["stationary_branch_present"]),
            "quotient_before_generator_present": bool(identity["predicates"]["quotient_before_generator_present"]),
            "metric_guard_present": bool(identity["predicates"]["metric_guard_present"]),
            "governing_update_promoted": bool(identity["predicates"]["governing_update_promoted"]),
            "explicit_lawful_completion_present": bool(identity["predicates"]["explicit_lawful_completion_present"]),
        }
    )

    bridge_phase = ratio_count(
        {
            "cycle_12_can_open": bool(bridge["cycle_12_can_open"]),
            "pie_v1_cycle_1_can_open": bool(bridge["pie_v1_0_cycle_1_can_open"]),
            "blocking_frontiers_empty": len(bridge.get("blocking_frontiers", [])) == 0,
        }
    )

    externalization_phase = ratio_count(
        {
            "cycle_1_can_close": bool(cycle2["cycle_1_can_close"]),
            "cycle_2_can_open": bool(cycle2["cycle_2_can_open"]),
            "ask_is_external_physical_pressure": cycle2["cycle_2_ask_class"] == "external_physical_pressure_justification",
            "internal_open_empty": len(cycle2["cycle_1_closure"]["partition"]["internal_open"]) == 0,
            "external_pressure_nonempty": len(cycle2["cycle_1_closure"]["partition"]["external_pressure"]) > 0,
        }
    )

    phases = {
        "entry_phase": entry_phase,
        "support_phase": support_phase,
        "introspection_phase": introspection_phase,
        "bridge_phase": bridge_phase,
        "externalization_phase": externalization_phase,
    }

    inherited_total = phase_totals(entry_phase, bridge_phase)
    native_total = phase_totals(support_phase, introspection_phase, externalization_phase)
    combined_total = phase_totals(entry_phase, support_phase, introspection_phase, bridge_phase, externalization_phase)

    basin_vector = {
        "entry": entry_phase["score"],
        "support": support_phase["score"],
        "introspection": introspection_phase["score"],
        "bridge": bridge_phase["score"],
        "externalization": externalization_phase["score"],
    }

    cycle11_basin_confirmed = inherited_total["score"] == 1.0 and native_total["score"] == 1.0
    core_epoch_transition = bool(identity["predicates"]["governing_update_promoted"])
    cross_domain_multi_defect = float(audit["tests"]["cross_domain_multi_defect"])
    causal_multitraversal_count = int(audit["tests"]["causal_multitraversal_count"])

    return {
        "schema": "cycle_11_basin_monitor_v0_1",
        "active_version": "PIE_v1.1",
        "hypothesis": "Cycle 11 acts as a causal basin in which accumulated cross-lane support and carried residue force introspective promotion of the governing update object before the next cycle can externalize physical justification pressure.",
        "phases": phases,
        "basin_vector": basin_vector,
        "basin_evidence_inherited": inherited_total,
        "basin_evidence_native": native_total,
        "basin_evidence_combined": combined_total,
        "numeric_witness": {
            "causal_multitraversal_count": causal_multitraversal_count,
            "cross_domain_multi_defect": cross_domain_multi_defect,
            "representative_epoch": cycle2["representative_epoch"],
            "placement_loss": cycle2["placement_loss"],
        },
        "epoch_transition": {
            "governing_update_promoted": core_epoch_transition,
            "verdict": identity["verdict"],
            "version_name": identity["version_name"],
        },
        "residue_class_shift": {
            "internal_open_empty": len(cycle2["cycle_1_closure"]["partition"]["internal_open"]) == 0,
            "external_pressure_nonempty": len(cycle2["cycle_1_closure"]["partition"]["external_pressure"]) > 0,
            "ask_class": cycle2["cycle_2_ask_class"],
        },
        "cycle_11_basin_confirmed": cycle11_basin_confirmed,
        "monitor_state": "CYCLE_11_BASIN_CONFIRMED" if cycle11_basin_confirmed else "CYCLE_11_BASIN_PARTIAL",
        "reason": (
            "The monitor confirms the basin only if inherited Cycle 11 entry/bridge structure and native promoted support/introspection/externalization "
            "all score maximally under one reconstructed causal chain."
        ),
        "sources": {
            "cycle11_selfdiag": str(SELFDIAG_JSON),
            "update_law_self_audit": str(AUDIT_JSON),
            "identity_boundary": str(IDENTITY_JSON),
            "epoch_bridge": str(BRIDGE_JSON),
            "cycle2_gate": str(CYCLE2_JSON),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    inherited_total = receipt["basin_evidence_inherited"]
    native_total = receipt["basin_evidence_native"]
    combined_total = receipt["basin_evidence_combined"]
    phases = receipt["phases"]
    witness = receipt["numeric_witness"]
    return "\n".join(
        [
            "# CYCLE_11_BASIN_MONITOR_v0_1",
            "",
            r"\[",
            r"\boxed{\text{Cycle 11 basin monitor}}",
            r"\]",
            "",
            r"\[",
            rf"B_{{11}}^{{\rm inh}}=\frac{{{inherited_total['count']}}}{{{inherited_total['total']}}}={inherited_total['score']:.6f},\qquad "
            rf"B_{{11}}^{{\rm nat}}=\frac{{{native_total['count']}}}{{{native_total['total']}}}={native_total['score']:.6f}",
            r"\]",
            "",
            r"\[",
            rf"B_{{11}}^{{\rm entry}}={phases['entry_phase']['count']}/{phases['entry_phase']['total']},\qquad "
            rf"B_{{11}}^{{\rm bridge}}={phases['bridge_phase']['count']}/{phases['bridge_phase']['total']},\qquad "
            rf"B_{{11}}^{{\rm support}}={phases['support_phase']['count']}/{phases['support_phase']['total']}",
            r"\]",
            "",
            r"\[",
            rf"B_{{11}}^{{\rm intro}}={phases['introspection_phase']['count']}/{phases['introspection_phase']['total']},\qquad "
            rf"B_{{11}}^{{\rm ext}}={phases['externalization_phase']['count']}/{phases['externalization_phase']['total']},\qquad "
            rf"B_{{11}}=\frac{{{combined_total['count']}}}{{{combined_total['total']}}}={combined_total['score']:.6f}",
            r"\]",
            "",
            r"\[",
            rf"N_{{\rm multitraversal}}={witness['causal_multitraversal_count']},\qquad "
            rf"\Delta_{{\Phi,\rm multi}}={witness['cross_domain_multi_defect']:.12f},\qquad "
            rf"e_{{\rm rep}}={witness['representative_epoch']}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{EpochTransition}}={1 if receipt['epoch_transition']['governing_update_promoted'] else 0},\qquad "
            rf"\operatorname{{ResidueShift}}={1 if receipt['residue_class_shift']['internal_open_empty'] and receipt['residue_class_shift']['external_pressure_nonempty'] else 0}",
            r"\]",
            "",
            f"- monitor_state: {receipt['monitor_state']}",
            f"- reason: {receipt['reason']}",
        ]
    )


def main() -> None:
    load_module(SELFDIAG_TOOL, "cycle_11_self_diagnostic_closure_check_v0_1_boot").main()
    load_module(CYCLE2_GATE_TOOL, "run_pie_v1_1_cycle_2_gate_check_v0_1_boot").main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
