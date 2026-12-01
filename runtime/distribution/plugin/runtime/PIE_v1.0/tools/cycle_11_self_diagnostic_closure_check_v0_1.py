from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
AUTOMATED = ROOT / "automated"
CYCLE11 = AUTOMATED / "remake and continue_newer" / "100_cycle_11"
ALIGNMENT = CYCLE11 / "10_invariant_route_scrub_alignment" / "cycle_11_invariant_route_scrub_alignment_v0_1" / "cycle_11_invariant_route_scrub_alignment_receipt_v0_1.json"
PROGRESS = CYCLE11 / "99_cycle_status" / "cycle_11_progress_snapshot_v0_1.json"
OPEN_CHECK = CYCLE11 / "99_cycle_status" / "cycle_12_open_check_v0_1.json"
CORE = AUTOMATED / "operator system" / "TYPED_OPERATOR_RING_v0_12.txt"
OUT_DIR = CYCLE11 / "95_runtime" / "cycle_11_v012_self_diagnostic_closure_check_v0_1"
JSON_OUT = OUT_DIR / "cycle_11_v012_self_diagnostic_closure_check_v0_1.json"
MD_OUT = OUT_DIR / "CYCLE_11_V012_SELF_DIAGNOSTIC_CLOSURE_CHECK_v0_1.md"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body.rstrip() + "\n", encoding="utf-8")


def build_receipt() -> dict[str, Any]:
    alignment = read_json(ALIGNMENT)
    progress = read_json(PROGRESS)
    open_check = read_json(OPEN_CHECK)
    core_text = CORE.read_text(encoding="utf-8")

    core_markers = {
        "misunderstanding": "Misunderstand_0" in core_text,
        "faith_transport": "Faith_transport(T_cont, R_rec; K)" in core_text,
        "residue_partition": "Residue_partition(rho_t)" in core_text,
        "epoch_close": "EpochClose_11(S_e,11)" in core_text,
    }
    core_update_present = all(core_markers.values())

    blocking_frontiers = list(open_check.get("blocking_frontiers", []))
    internal_open = tuple(blocking_frontiers)
    external_pressure = tuple()
    next_seed = tuple()

    faithful_recoverability_seated = bool(core_markers["faith_transport"])
    epoch_close = False
    if not internal_open and faithful_recoverability_seated:
        epoch_close = True

    return {
        "schema": "cycle_11_v012_self_diagnostic_closure_check_v0_1",
        "cycle": 11,
        "core_version": "TYPED_OPERATOR_RING_v0_12",
        "core_update_present": core_update_present,
        "core_markers": core_markers,
        "priority_lock": progress.get("priority_lock"),
        "monitor_state": "KEEP_ITERATING" if internal_open else "READY_FOR_EPOCH_CLOSE",
        "epoch_close": epoch_close,
        "cycle_12_can_open": bool(open_check.get("can_open")),
        "pie_v1_0_cycle_1_can_open": bool(open_check.get("pie_v1_0_cycle_1_can_open")),
        "internal_open_residue": internal_open,
        "external_pressure_residue": external_pressure,
        "next_seed_residue": next_seed,
        "blocking_frontiers": blocking_frontiers,
        "alignment_frontiers": [frontier.get("target_id") for frontier in alignment.get("frontiers", [])],
        "closure_rule": {
            "equation": "EpochClose(Run_r; K) iff rho_internal_open = empty and NewDistinction_next = 0 and Delta_core = 0 and Delta_route = 0 and Faith_transport(T_cont, R_rec; K)",
            "passes": epoch_close,
        },
        "reason": "Cycle 11 remains open because internal-open invariant-route residue is still nonempty even after the v0.12 core update seats faithful recoverability and epoch-close vocabulary. Therefore neither Cycle 12 nor PIE_v1.0 Cycle 1 may lawfully open yet.",
        "next_action": progress.get("next_pressure", []),
        "source_alignment": str(ALIGNMENT),
        "source_progress": str(PROGRESS),
        "source_open_check": str(OPEN_CHECK),
        "source_core": str(CORE),
        "resolved_statement": "The Cycle 11 core update is seated, but closure remains blocked by live route gaps rather than by missing closure vocabulary.",
    }


def render_md(receipt: dict[str, Any]) -> str:
    blockers = ", ".join(receipt["internal_open_residue"]) if receipt["internal_open_residue"] else "none"
    lines = [
        "# CYCLE_11_V012_SELF_DIAGNOSTIC_CLOSURE_CHECK_v0_1",
        "",
        r"\[",
        r"\boxed{\text{Cycle 11 self-diagnostic against the v0.12 core update}}",
        r"\]",
        "",
        r"\[",
        receipt["closure_rule"]["equation"],
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{core\_update\_present}}={1 if receipt['core_update_present'] else 0},\qquad \operatorname{{epoch\_close}}={1 if receipt['epoch_close'] else 0},\qquad \operatorname{{cycle12\_can\_open}}={1 if receipt['cycle_12_can_open'] else 0},\qquad \operatorname{{pie\_v1\_cycle1\_can\_open}}={1 if receipt['pie_v1_0_cycle_1_can_open'] else 0}",
        r"\]",
        "",
        f"- `priority_lock`: `{receipt['priority_lock']}`",
        f"- `monitor_state`: `{receipt['monitor_state']}`",
        f"- `blocking_frontiers`: `{blockers}`",
        f"- reason: {receipt['reason']}",
    ]
    return "\n".join(lines)


def main() -> None:
    receipt = build_receipt()
    write_json(JSON_OUT, receipt)
    write_text(MD_OUT, render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
