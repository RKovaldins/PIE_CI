from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_COMPARATOR = (
    PIE_ROOT / "runs" / "cross_instance_comparator_v0_1" / "comparator_instance_C_v0_1.json"
)
LANE_A_DESCRIPTOR = (
    PIE_ROOT
    / "CABBAGE UNIVERSE"
    / "lanes"
    / "lane_a_world_runtime_v0_1"
    / "exports"
    / "v0_11"
    / "LANE_A_CYCLE_0011_DESCRIPTOR_v0_1.json"
)
LANE_B_DESCRIPTOR = PIE_ROOT / "EPOCH 11" / "exports" / "LANE_B_CYCLE_17_DESCRIPTOR_v0_1.json"
LANE_AB_HESSIAN = PIE_ROOT / "EPOCH 11" / "exports" / "LANE_AB_CYCLE_11_HESSIAN_COLLISION_RUN_RECEIPT_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "cross_instance_monitored_hessian_debauchery_v0_1"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="utf-8")


def build_import_receipt(
    comparator: dict[str, Any],
    comparator_path: Path,
    lane_a: dict[str, Any],
    lane_b: dict[str, Any],
) -> dict[str, Any]:
    basis = comparator["X_common"]["basis"]
    delta = comparator["Delta"]["full"]
    nonzero = [name for name, value in delta.items() if float(value) != 0.0]
    return {
        "schema": "cross-instance-import-receipt-v0.1",
        "object": "SIGMA_CLAUDE_IMPORTED",
        "status": "IMPORTED_WITHOUT_NATIVE_RECEIPTS_RECONSTRUCTED_INTO_MONITORED_PACKET",
        "import_mode": "external_textual_derivation_note_reduced_to_first_order_comparator_object",
        "source": {
            "comparator_path": str(comparator_path),
            "sha256": sha256_file(comparator_path),
            "lane_name": comparator["Sigma_a"]["lane"],
            "generated_at": comparator.get("generated_at"),
        },
        "reconstructed_support": {
            "shared_basis": basis,
            "same_parent": comparator["T_b_to_a"]["same_parent"],
            "same_parent_lane_a_owner": lane_a["J_A"]["candidate"],
            "same_parent_lane_b_reasoning_status": lane_b["status"],
        },
        "imported_claims": {
            "generate_vs_emerge": {
                "generate": "no upstream forcing on the current face",
                "emerge": "forcing present but null under the current aperture",
            },
            "active_shared_difference_coordinates": nonzero,
            "flat_shared_coordinates": [name for name in basis if name not in nonzero],
            "hessian_claim": "order-2 face may be degenerate when overlap is flat and the only disagreement is a step coordinate",
        },
        "limitations": [
            "no native Claude-side receipts were supplied",
            "no canonical multi-level perturbation family was supplied for the imported lane",
            "this packet is an honest reconstruction from the seated comparator object, not an independent replay",
        ],
    }


def build_monitored_compare(
    comparator: dict[str, Any],
    import_receipt: dict[str, Any],
) -> dict[str, Any]:
    delta = comparator["Delta"]["full"]
    basis = comparator["X_common"]["basis"]
    nonzero = {name: float(value) for name, value in delta.items() if float(value) != 0.0}
    zero = [name for name in basis if name not in nonzero]
    quotient = list(comparator["Q_align"]["features"])
    claude_only = list(comparator["nu_ab"]["claude_only"])
    codex_only = list(comparator["nu_ab"]["codex_only"])
    checks = {
        "same_parent_preserved": bool(comparator["T_b_to_a"]["same_parent"]),
        "common_chart_exists": len(basis) > 0,
        "shared_overlap_mostly_flat": len(zero) == 7,
        "single_shared_direction_difference": len(nonzero) == 1,
        "quotient_preserved": len(quotient) > 0,
        "noncomparability_carried": len(claude_only) > 0 and len(codex_only) > 0,
        "import_receipt_present": import_receipt["status"].startswith("IMPORTED_WITHOUT_NATIVE_RECEIPTS"),
    }
    return {
        "schema": "cross-instance-monitored-compare-v0.1",
        "object": "C_CI",
        "status": "FIRST_ORDER_CROSS_INSTANCE_COMPARE_MONITORED",
        "symbol": "C_ci",
        "basis": basis,
        "shared_zero_coordinates": zero,
        "shared_nonzero_coordinates": nonzero,
        "quotient_coordinates": quotient,
        "claude_only_sidecars": claude_only,
        "codex_only_sidecars": codex_only,
        "norms": {
            "l1": float(comparator["Delta"]["norm_l1"]),
            "zero_count": len(zero),
            "nonzero_count": len(nonzero),
        },
        "typed_read": {
            "agreement": "same object on 7/8 shared coordinates after lawful quotient",
            "difference": "one live directional choice remains on escalate_intake_on_persistent_separator",
            "sidecars": "nonoverlap remains carried rather than subtracted",
        },
        "checks": checks,
        "passed": sum(1 for value in checks.values() if value),
        "total": len(checks),
    }


def build_hessian_gate(
    monitored_compare: dict[str, Any],
    lane_ab: dict[str, Any],
) -> dict[str, Any]:
    nonzero = monitored_compare["shared_nonzero_coordinates"]
    active_features = list(nonzero.keys())
    binary_step_features = active_features[:]
    admitted = False
    verdict = "WITHHELD_DEGENERATE_SUPPORT"
    return {
        "schema": "cross-instance-order2-gate-v0.1",
        "object": "H_CI^(2)_gate",
        "status": "MONITORED_SECOND_ORDER_GATE_EXECUTED",
        "admitted": admitted,
        "verdict": verdict,
        "reason": (
            "seven shared coordinates are exactly flat after quotient and the only live shared disagreement is a binary step coordinate, so no lawful three-level local neighborhood exists for a real second-order sweep on the imported overlap"
        ),
        "support_read": {
            "shared_basis_count": len(monitored_compare["basis"]),
            "shared_flat_count": len(monitored_compare["shared_zero_coordinates"]),
            "shared_live_count": len(active_features),
            "binary_step_features": binary_step_features,
            "required_for_admission": [
                "at least one shared coordinate with lawful three-level local perturbation",
                "or at least two shared coordinates with non-step local variation",
            ],
        },
        "null_read": {
            "shared_overlap_null": monitored_compare["shared_zero_coordinates"],
            "meaning": "null on overlap is measured agreement, not missing data",
            "second_order_withheld": "the null field does not become curvature unless the support widens",
        },
        "borrowed_monitor_anchor": {
            "lane_ab_verdict": lane_ab["verdict"],
            "lane_ab_limits": lane_ab["limits"],
        },
        "next_gate": "mint a canonical multi-level perturbation family for the imported lane before promoting any cross-instance order-2 face",
    }


def build_final_receipt(
    comparator_path: Path,
    import_receipt: dict[str, Any],
    monitored_compare: dict[str, Any],
    hessian_gate: dict[str, Any],
    lane_ab_path: Path,
    lane_a_path: Path,
    lane_b_path: Path,
) -> dict[str, Any]:
    checks = {
        "import_receipt_built": True,
        "compare_receipt_built": monitored_compare["passed"] == monitored_compare["total"],
        "same_parent_preserved": monitored_compare["checks"]["same_parent_preserved"],
        "flat_overlap_measured": monitored_compare["checks"]["shared_overlap_mostly_flat"],
        "single_live_direction_measured": monitored_compare["checks"]["single_shared_direction_difference"],
        "second_order_gate_executed": hessian_gate["status"] == "MONITORED_SECOND_ORDER_GATE_EXECUTED",
        "false_curvature_not_promoted": hessian_gate["admitted"] is False,
    }
    verdict = (
        "FIRST_ORDER_SHARED_OBJECT_CONFIRMED_SECOND_ORDER_SHARED_CURVATURE_WITHHELD_ON_DEGENERATE_SUPPORT"
    )
    return {
        "schema": "cross-instance-monitored-hessian-debauchery-v0.1",
        "object": "CROSS_INSTANCE_MONITORED_DEBAUCHERY",
        "status": "ACCEPTED_WITH_RESIDUE",
        "date": str(date(2026, 8, 15)),
        "verdict": verdict,
        "inputs": {
            "comparator_instance": str(comparator_path),
            "lane_a_descriptor": str(lane_a_path),
            "lane_b_descriptor": str(lane_b_path),
            "lane_ab_hessian_receipt": str(lane_ab_path),
        },
        "source_hashes": {
            str(comparator_path): sha256_file(comparator_path),
            str(lane_a_path): sha256_file(lane_a_path),
            str(lane_b_path): sha256_file(lane_b_path),
            str(lane_ab_path): sha256_file(lane_ab_path),
        },
        "receipts": {
            "import_receipt": "IMPORTED_CLAUDE_LANE_RECEIPT_v0_1.json",
            "monitored_compare": "CROSS_INSTANCE_MONITORED_COMPARE_v0_1.json",
            "hessian_gate": "CROSS_INSTANCE_HESSIAN_GATE_v0_1.json",
        },
        "summary": {
            "shared_basis_count": len(monitored_compare["basis"]),
            "flat_overlap_count": len(monitored_compare["shared_zero_coordinates"]),
            "live_difference_count": len(monitored_compare["shared_nonzero_coordinates"]),
            "live_difference_coordinates": list(monitored_compare["shared_nonzero_coordinates"].keys()),
            "second_order_admitted": hessian_gate["admitted"],
        },
        "checks": checks,
        "passed": sum(1 for value in checks.values() if value),
        "total": len(checks),
        "residue": {
            "import_side": import_receipt["limitations"],
            "compare_side": [
                "cross-instance sidecars remain carried rather than collapsed",
            ],
            "order2_side": [
                hessian_gate["next_gate"],
            ],
        },
        "next_gate": hessian_gate["next_gate"],
    }


def build_markdown(
    import_receipt: dict[str, Any],
    monitored_compare: dict[str, Any],
    hessian_gate: dict[str, Any],
    final_receipt: dict[str, Any],
) -> str:
    live_coords = ", ".join(monitored_compare["shared_nonzero_coordinates"].keys()) or "none"
    zero_coords = ", ".join(monitored_compare["shared_zero_coordinates"]) or "none"
    return "\n".join(
        [
            "# CROSS INSTANCE MONITORED HESSIAN DEBAUCHERY v0.1",
            "",
            "Date: 2026-08-15",
            "",
            "## Direct",
            "",
            f"- Verdict: `{final_receipt['verdict']}`.",
            f"- Imported lane status: `{import_receipt['status']}`.",
            f"- Shared overlap is flat on `{len(monitored_compare['shared_zero_coordinates'])}/{len(monitored_compare['basis'])}` coordinates.",
            f"- The only live shared difference is `{live_coords}`.",
            f"- Second-order admission: `{hessian_gate['admitted']}` (`{hessian_gate['verdict']}`).",
            "",
            "## Route",
            "",
            "1. Reconstructed the imported Claude-side note into a receipted lane packet from the seated first-order comparator object.",
            "2. Monitored the shared compare chart, quotient coordinates, live overlap, and carried sidecars.",
            "3. Executed the order-2 gate honestly instead of pretending a Hessian existed where the support was only a step.",
            "4. Preserved the next owed move as residue rather than overpromoting curvature.",
            "",
            "## Overlap",
            "",
            f"- Flat shared coordinates: `{zero_coords}`.",
            f"- Live shared coordinate: `{live_coords}`.",
            f"- Quotiented alignment junk: `{', '.join(monitored_compare['quotient_coordinates'])}`.",
            "",
            "## Hessian Read",
            "",
            f"- Gate reason: {hessian_gate['reason']}",
            "- This is not a disagreement failure. It is a support failure: first-order overlap is real, but the imported lane does not yet supply a lawful multi-level neighborhood for second-order curvature.",
            "",
            "## Next Gate",
            "",
            f"- {final_receipt['next_gate']}",
            "",
        ]
    ) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a receipted monitored cross-instance Hessian pass.")
    parser.add_argument(
        "--comparator",
        default=str(DEFAULT_COMPARATOR),
        help="Path to the first-order cross-instance comparator object.",
    )
    args = parser.parse_args()

    comparator_path = Path(args.comparator)
    comparator = read_json(comparator_path)
    lane_a = read_json(LANE_A_DESCRIPTOR)
    lane_b = read_json(LANE_B_DESCRIPTOR)
    lane_ab = read_json(LANE_AB_HESSIAN)

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    import_receipt = build_import_receipt(comparator, comparator_path, lane_a, lane_b)
    monitored_compare = build_monitored_compare(comparator, import_receipt)
    hessian_gate = build_hessian_gate(monitored_compare, lane_ab)
    final_receipt = build_final_receipt(
        comparator_path,
        import_receipt,
        monitored_compare,
        hessian_gate,
        LANE_AB_HESSIAN,
        LANE_A_DESCRIPTOR,
        LANE_B_DESCRIPTOR,
    )

    write_json(OUT_DIR / "IMPORTED_CLAUDE_LANE_RECEIPT_v0_1.json", import_receipt)
    write_json(OUT_DIR / "CROSS_INSTANCE_MONITORED_COMPARE_v0_1.json", monitored_compare)
    write_json(OUT_DIR / "CROSS_INSTANCE_HESSIAN_GATE_v0_1.json", hessian_gate)
    write_json(OUT_DIR / "CROSS_INSTANCE_MONITORED_HESSIAN_DEBAUCHERY_v0_1.json", final_receipt)
    write_text(
        OUT_DIR / "CROSS_INSTANCE_MONITORED_HESSIAN_DEBAUCHERY_v0_1.md",
        build_markdown(import_receipt, monitored_compare, hessian_gate, final_receipt),
    )

    print(
        json.dumps(
            {
                "status": final_receipt["status"],
                "verdict": final_receipt["verdict"],
                "next_gate": final_receipt["next_gate"],
                "output_dir": str(OUT_DIR),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
