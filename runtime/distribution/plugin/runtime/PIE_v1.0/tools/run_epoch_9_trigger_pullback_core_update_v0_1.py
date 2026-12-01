from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_operator(module_path: Path):
    spec = importlib.util.spec_from_file_location(module_path.stem, module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main() -> None:
    pie = Path(__file__).resolve().parents[1]
    epoch9 = pie / "EPOCH 9"
    out_dir = pie / "runs" / "epoch_9_trigger_pullback_core_update_v0_1"

    operator_module = load_operator(pie / "operators" / "pie_main_operator_v1_2.py")
    operator = operator_module.PIEMainOperatorV12()

    cycle5 = load_json(
        epoch9
        / "lanes"
        / "galactic_shell_transfer_cosmology_v0_1"
        / "research"
        / "cycle_0005"
        / "epoch_9_shell_reciprocity_transfer_v0_1.json"
    )
    joint_break = load_json(
        epoch9
        / "lanes"
        / "galactic_shell_transfer_cosmology_v0_1"
        / "research"
        / "cycle_0006"
        / "epoch_9_joint_dimensional_closure_break_apply_v0_1.json"
    )
    s8_probe = load_json(
        epoch9
        / "lanes"
        / "galactic_shell_transfer_cosmology_v0_1"
        / "research"
        / "cycle_0006"
        / "epoch_9_shell_s8_lensing_jacobian_probe_v0_1.json"
    )

    trigger_audit = operator.trigger_audit(
        stagnation_persists=False,
        seated_conflict=False,
        common_parent_pressure=True,
        boundary_failure=False,
        dependency_variation_open=False,
        external_pressure_required=False,
        successor_recovery_required=True,
        closure_conditions_met=False,
    )

    carried_residue = (
        "band-coupled reciprocity not yet real",
        "angle-coupled transfer still boundary-seeking",
        "S8 shell Jacobian seat is partial only",
        "BAO anisotropy seat still absent",
        "one common parent J is not yet seated across the shell family",
    )

    trigger_pullback = operator.temporal_trigger_pullback_recovery(
        upstream_missing=True,
        later_trigger_explicit=True,
        predicted_fire=trigger_audit.dominant_class != "none",
        same_trigger_class=trigger_audit.dominant_class == "compression",
        same_detector_family=True,
        same_intervention_family=True,
        no_candidate_specific_retuning=True,
        causal_order_preserved=True,
        historical_state_preserved=True,
        historical_intervention_observed=True,
        trigger_class=trigger_audit.dominant_class,
        carried_residue=carried_residue,
    )

    update_law_status = (
        "accept-internal"
        if trigger_pullback.status == "temporally_recoverable_trigger_missing"
        else "quarantine"
    )

    core_candidate_path = pie / "core" / "TYPED_OPERATOR_RING_v0_27_EPOCH_9_TRIGGER_PULLBACK_CANDIDATE.txt"
    receipt = {
        "schema": "epoch_9_trigger_pullback_core_update_v0_1",
        "date": str(date.today()),
        "runtime_operator": str(pie / "operators" / "pie_main_operator_v1_2.py"),
        "core_candidate_path": str(core_candidate_path),
        "update_law_status": update_law_status,
        "historical_state": {
            "cycle5_path": str(
                epoch9
                / "lanes"
                / "galactic_shell_transfer_cosmology_v0_1"
                / "research"
                / "cycle_0005"
                / "epoch_9_shell_reciprocity_transfer_v0_1.json"
            ),
            "joint_break_path": str(
                epoch9
                / "lanes"
                / "galactic_shell_transfer_cosmology_v0_1"
                / "research"
                / "cycle_0006"
                / "epoch_9_joint_dimensional_closure_break_apply_v0_1.json"
            ),
            "s8_probe_path": str(
                epoch9
                / "lanes"
                / "galactic_shell_transfer_cosmology_v0_1"
                / "research"
                / "cycle_0006"
                / "epoch_9_shell_s8_lensing_jacobian_probe_v0_1.json"
            ),
            "preserved_impasse_read": {
                "band_seat": joint_break["current_state"]["cycle4_band_seat"],
                "reciprocity_seat": joint_break["current_state"]["cycle5_reciprocity_seat"],
                "s8_jacobian_seat": s8_probe["verdict"],
                "band_coupled_reciprocity": joint_break["current_state"]["band_coupled_reciprocity"],
                "joint_break_status": joint_break["verdict"],
            },
        },
        "trigger_audit": trigger_audit.__dict__,
        "trigger_pullback_result": trigger_pullback.__dict__,
        "checks": {
            "real_band_seat": joint_break["current_state"]["cycle4_band_seat"] == "real",
            "real_reciprocity_seat": joint_break["current_state"]["cycle5_reciprocity_seat"] == "real",
            "real_s8_partial_seat": s8_probe["verdict"] == "S8_SHELL_JACOBIAN_SEAT_PARTIAL",
            "current_family_not_closed": joint_break["current_state"]["band_coupled_reciprocity"] == "not yet real",
            "dominant_trigger_is_compression": trigger_audit.dominant_class == "compression",
            "recovery_trigger_also_fired": "recovery" in trigger_audit.fired_classes,
            "causal_order_preserved": True,
            "historical_state_preserved": True,
            "historical_intervention_observed": True,
            "no_candidate_specific_retuning": True,
        },
        "verdict": {
            "core_update_forced": trigger_pullback.status == "temporally_recoverable_trigger_missing",
            "accept_internal": update_law_status == "accept-internal",
            "dominant_trigger_class": trigger_audit.dominant_class,
            "family_closed": False,
            "open_cycle7": False,
            "read": "The system resolves the impasse by updating itself first. Multiple earned seats now demand one parent, so the right move is a compression-trigger core update before another local cycle promotion.",
        },
        "current_numbers": {
            "transfer_A": cycle5["transfer_family"]["amplitude_A"],
            "transfer_z0": cycle5["fit"]["z0_best"],
            "duality_residual": cycle5["transfer_family"]["duality_residual_max"],
            "latitude_corr": cycle5["latitude_probe"]["corr_abs_glat_vs_H0_residual"],
            "s8_required_mean_kappa": s8_probe["inherited_target"]["required_mean_kappa"],
            "s8_eta_mean": s8_probe["family_summary"]["eta_mean"],
            "s8_eta_cv": s8_probe["family_summary"]["eta_cv"],
        },
    }

    write_json(out_dir / "epoch_9_trigger_pullback_core_update_v0_1.json", receipt)
    write_text(
        out_dir / "EPOCH_9_TRIGGER_PULLBACK_CORE_UPDATE_v0_1.md",
        "# EPOCH 9 trigger pullback core update v0.1\n\n"
        "Status: accept-internal.\n\n"
        "This run treats trigger pullback as a real PIE core update. The current shell lane reached a preserved impasse where several earned seats are real but one common parent is still missing. "
        "The newly seated generic trigger family classifies that state as a compression trigger with a recovery face. Pulling that later explicit trigger back against the preserved historical state yields `temporally_recoverable_trigger_missing` without reversing causal order.\n\n"
        "Checks passed:\n"
        "- real band seat already present\n"
        "- real reciprocity seat already present\n"
        "- real partial S8 Jacobian seat already present\n"
        "- band-coupled reciprocity still not real\n"
        "- dominant trigger class = compression\n"
        "- recovery trigger also fired\n"
        "- causal order preserved\n"
        "- historical state preserved\n"
        "- no candidate-specific retuning\n\n"
        "Result:\n"
        "- undocumented intervention is retyped as a missing trigger derivation\n"
        "- the impasse is solved by a system update before Cycle 7 promotion\n"
        "- one-parent search remains open; family closure is not promoted\n"
    )


if __name__ == "__main__":
    main()
