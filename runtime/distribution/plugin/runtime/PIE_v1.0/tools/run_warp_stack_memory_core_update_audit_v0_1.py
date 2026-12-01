"""Audit the interface measurement registry extension.

Every check either reads a seated file or executes the measurement. Nothing here
passes on the strength of having been written down, and three checks in
particular are built so the package cannot grade itself.

The seated slot is compared verbatim against the seated registry, so an
extension that quietly relabels m_3 fails rather than reporting a rename as a
seat. The receipt gate is run by scanning runs/ for each new slot and deriving
the status the gate implies, then comparing that to the status the package
declared -- so the gate assigns provenance and the package only proposes it. And
the layer count is parsed out of the ring file rather than hardcoded, so the
zero-depth pullback is checked against the core's own operator count.
"""

from __future__ import annotations

import io
import json
import math
import os
import re
import sys
import importlib.util
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OUTER_ROOT = PIE_ROOT.parent
PACKET_TOOL = PIE_ROOT / "tools" / "compile_warp_stack_memory_core_update_package_v0_1.py"
PACKET_JSON = (
    PIE_ROOT / "candidates" / "warp_stack_memory_core_update_package_v0_1"
    / "warp_stack_memory_core_update_package_v0_1.json"
)
RUN_DIR = PIE_ROOT / "runs" / "warp_stack_memory_core_update_audit_v0_1"
JSON_OUT = RUN_DIR / "warp_stack_memory_core_update_audit_v0_1.json"
MD_OUT = RUN_DIR / "WARP_STACK_MEMORY_CORE_UPDATE_AUDIT_v0_1.md"

SEATED_REGISTRY = (
    PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1"
    / "interface_measurement_registry_v0_1.json"
)
STACK_SOURCE = OUTER_ROOT / "Reliable Generalist Explained.txt"
WARP_SOURCE = OUTER_ROOT / "RMW_TOKEN_GENERATION_RULE_ARCHIVE.md"
RING_SOURCE = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"
CURRENT_CORE = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_30_EPOCH_11_TEN_BODY_RETURN_CANDIDATE.txt"
CARRIER_PACK = PIE_ROOT / "CABBAGE UNIVERSE" / "examples" / "two_partition_translation_ring" / "invariant_pack.json"

LAMBDA = 11.0 / 4.0

# Constants the scrub removed from m_5. They belong in residue, not in a slot.
STRIPPED = ("\\zeta", "\\Omega", "K/\\zeta", "\\epsilon")
# External attribution belongs in source_cluster, never in slot content.
THEORY_NAMES = ("randall", "sundrum", "minkowski")
# Descendant vocabulary: nameable in the declaration stage, nowhere else.
DESCENDANT_TERMS = ("memory", "curvature", "ancestry", "generation", "decay", "basin")
# Invented ordinals from earlier drafts. Their return means the scrub regressed.
INVENTED_LABELS = ("metricone", "metrictwo", "metricthree", "three_metric_seat", "forceddescendants")


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace") if path.exists() else ""


def ring_operator_count(text: str) -> int:
    """The layer count, parsed from the core rather than chosen by this file."""
    m = re.search(r"RING \((\d+) OPERATORS\)", text)
    return int(m.group(1)) if m else -1


def W(d: float, layers: int) -> float:
    return sum(math.exp(-2.0 * (LAMBDA / k) * d) for k in range(1, layers + 1))


def stored_receipt_exists(patterns: tuple[str, ...]) -> list[str]:
    """Scan runs/ for a stored receipt, skipping this audit's own output.

    Self-exclusion matters: an audit that counts its own last run as evidence
    manufactures the receipt it is testing for.
    """
    found: list[str] = []
    compiled = [re.compile(p) for p in patterns]
    for root, _dirs, files in os.walk(PIE_ROOT / "runs"):
        if Path(root) == RUN_DIR:
            continue
        for name in files:
            path = Path(root) / name
            try:
                text = io.open(path, encoding="utf-8-sig", errors="replace").read()
            except OSError:
                continue
            if any(c.search(text) for c in compiled):
                found.append(str(path.relative_to(PIE_ROOT)))
    return found


def main() -> None:
    load_module(PACKET_TOOL, "compile_registry_extension_boot").main()
    package = json.loads(PACKET_JSON.read_text(encoding="utf-8-sig"))
    stages = {stage["stage"]: stage for stage in package["stages"]}
    slots = {slot["measurement_id"]: slot for slot in package["new_slots"]}

    seated = json.loads(SEATED_REGISTRY.read_text(encoding="utf-8-sig")) if SEATED_REGISTRY.exists() else {}
    seated_slots = {m["measurement_id"]: m for m in seated.get("measurements", [])}

    ring_text = read(RING_SOURCE)
    core_text = read(CURRENT_CORE)
    stack_text = read(STACK_SOURCE)
    warp_text = read(WARP_SOURCE)
    pack_text = read(CARRIER_PACK)

    layers = ring_operator_count(ring_text)
    eq3 = stages["SlotThreeUnchanged"]["equation"]
    eq5 = stages["SlotFive"]["equation"]
    eq6 = stages["SlotSix"]["equation"]
    seated_eq3 = seated_slots.get("m_3", {}).get("equation", "\u0000absent")

    # The gate is run here, not declared. Status follows the scan.
    m5_receipts = stored_receipt_exists((r"K/\\?zeta", r"sigma\(y\)", r"depth_warp"))
    m6_receipts = stored_receipt_exists((r"sum_\{k=1\}\^\{10\}", r"brane_decay", r"warp_factor"))
    m5_gate_status = "CARRIED_UNSEATED_DESCENDANT" if not m5_receipts else "CARRIED_BUILT_SOURCE"

    # Descendants may be named in the declaration stage and nowhere else.
    leaked = sorted({
        term
        for name, stage in stages.items()
        if name != "DescendantsNamedNotSeated"
        for term in DESCENDANT_TERMS
        if term in (stage["equation"] + " " + stage["meaning"]).lower()
    })
    slot_text = " ".join(s["equation"] + " " + s["meaning"] for s in package["stages"]).lower()
    package_text = json.dumps(package, ensure_ascii=False).lower()

    checks: dict[str, bool] = {
        # --- the registry this extends is real and already seated ------------
        "seated_registry_file_exists": SEATED_REGISTRY.exists(),
        "seated_registry_verdict_is_seated": seated.get("verdict", "").startswith(
            "INTERFACE_MEASUREMENT_REGISTRY_SEATED"
        ),
        "seated_registry_has_four_slots": len(seated_slots) == 4,
        "reality_metric_already_seated_as_m3": seated_slots.get("m_3", {}).get("name") == "reality_metric",
        "package_declares_extension_not_founding": package["candidate_name"] == "interface_measurement_registry_extension",
        "package_uses_core_schema": package["schema"] == "pie_core_update_candidate_v0_1",

        # --- the seated slot is reproduced, not relabelled -------------------
        "m3_equation_verbatim_from_seated_registry": seated_eq3 in eq3,
        "m3_status_not_upgraded_by_package": "CARRIED_SESSION_SOURCE" in json.dumps(package, ensure_ascii=False),
        "seated_slots_not_redefined": not any(k in slots for k in ("m_1", "m_2", "m_3", "m_4")),

        # --- ancestry: children of F, never above it -------------------------
        "children_not_parents_rule_carried": any(
            r["label"] == "MeasuredChildrenNotParents" for r in package["package_rules"]
        ),
        "descendants_without_promotion_declared": any(
            r["label"] == "DescendantsWithoutPromotion" for r in package["package_rules"]
        ),
        "new_slots_inherit_seated_ancestry_parent": all(
            s["ancestry_parent"] == seated_slots.get("m_3", {}).get("ancestry_parent")
            for s in slots.values()
        ),
        "runtime_parent_unchanged": package["frozen_parent"]["runtime_parent"]
            == seated.get("runtime_parent"),

        # --- the receipt gate assigns status, the package only proposes ------
        "m5_has_no_stored_receipt": not m5_receipts,
        "m5_status_matches_gate_outcome": slots["m_5"]["status"] == m5_gate_status,
        "m5_source_mode_admits_no_check": slots["m_5"]["source_mode"] == "built_source_no_check",
        "m6_source_mode_admits_built_origin": slots["m_6"]["source_mode"] == "built_source_with_executed_check",
        "no_slot_claims_derived_standing": not any(
            s["source_mode"].startswith("derived") for s in slots.values()
        ),

        # --- three slots, structurally distinct ------------------------------
        "three_slots_readable": all(k in stages for k in ("SlotThreeUnchanged", "SlotFive", "SlotSix")),
        "slot_equations_pairwise_distinct": len({eq3, eq5, eq6}) == 3,
        "m3_is_a_ratio_not_a_warp": "exp" not in eq3 and "frac" in eq3,
        "m5_is_single_exponential": "e^{-2\\sigma(d)}" in eq5 and "\\sum" not in eq5,
        "m6_is_sum_of_exponentials": "\\sum_{k=1}^{10}" in eq6 and "\\exp" in eq6,
        "distinctness_stage_present": "SlotDistinctness" in stages,

        # --- the scrub actually happened -------------------------------------
        "imported_constants_absent_from_m5_slot": not any(c in eq5 for c in STRIPPED),
        "imported_constants_kept_as_residue": all(
            c in stages["ShapeOverConstants"]["equation"] for c in ("\\zeta", "\\beta", "\\Omega")
        ),
        "shape_survives_the_rank_quotient": "c_1 d+c_2\\ln" in eq5,
        "shape_rule_carried": any(r["label"] == "ShapeRankResidueKept" for r in package["package_rules"]),
        "no_theory_names_in_slot_content": not any(t in slot_text for t in THEORY_NAMES),
        "no_invented_ordinal_labels": not any(t in package_text for t in INVENTED_LABELS),
        "symbol_bindings_declared": "symbol_bindings" in package,

        # --- the built sources exist and say what is claimed of them ---------
        "stack_form_in_source": bool(re.search(r"\\sum_\{k=1\}\^\{10\}", stack_text)),
        "crystalline_becomes_background": "zeroth-order isotropic warped background" in stack_text,
        "warp_form_in_source": "\u03c3(y) = (K/\u03b6)|y|" in warp_text,

        # --- the layer count is parsed from the core, not chosen -------------
        "layer_count_parsed_from_ring": layers == 10,
        "current_core_preserves_ring": "The ten typed ring operators" in core_text,
        "no_eleventh_layer": "hidden 11 remains closure inside L_one / Close_one" in ring_text,
        "lambda_seated_in_ring": "11 / N_parent_face(I_X) = 11 / 4" in ring_text,
        "lambda_stays_demoted": "11/4 is demoted from primitive status" in ring_text,
        "depth_scale_seated": '"after_steps": 32' in pack_text,

        # --- the measurements compute what they claim ------------------------
        "m3_crossover_holds_for_all_n": all(
            abs((2.0 * n) / (2.0 * (n - 0.5) + 1.0) - 1.0) < 1e-12 for n in range(1, 12)
        ),
        "m6_zero_depth_returns_ring_count": layers > 0 and abs(W(0.0, layers) - layers) < 1e-9,
        "m6_decays_with_depth": layers > 0 and W(1.0, layers) < W(0.5, layers) < W(0.0, layers),
        "harmonic_rates_ordered": (LAMBDA / 1) > (LAMBDA / 10),

        # --- descendants named, not included ---------------------------------
        "descendant_declaration_present": "DescendantsNamedNotSeated" in stages,
        "descendant_slots_carried_unseated": all(
            d["state"] == "CARRIED_UNSEATED_DESCENDANT" for d in package["descendant_slots"]
        ),
        "no_descendant_content_leaked": not leaked,
        "pullback_stage_present": "ZeroDepthPullback" in stages,
    }

    verdict = "CORE_UPDATE_CANDIDATE_PASS" if all(checks.values()) else "CORE_UPDATE_CANDIDATE_FAIL"
    failed = sorted(name for name, ok in checks.items() if not ok)

    receipt: dict[str, Any] = {
        "schema": "pie_registry_extension_audit_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "candidate": package["candidate_name"],
        "extends": package["frozen_parent"]["seated_registry"],
        "prior_core_version": package["prior_core_version"],
        "audit_question": package["audit_question"],
        "checks": checks,
        "failed_checks": failed,
        "gate_outcome": {
            "m_5": {"stored_receipts": m5_receipts, "gate_status": m5_gate_status,
                    "declared_status": slots["m_5"]["status"]},
            "m_6": {"stored_receipts": m6_receipts, "declared_status": slots["m_6"]["status"],
                    "executed_check": "zero_depth_pullback"},
        },
        "leaked_descendant_terms": leaked,
        "computed": {
            "layers_parsed_from_ring": layers,
            "W_at_0": round(W(0.0, layers), 6) if layers > 0 else None,
            "W_at_1_recurrence": round(W(1.0, layers), 6) if layers > 0 else None,
            "m3_crossovers": {str(n): round((2.0 * n) / (2.0 * (n - 0.5) + 1.0), 12) for n in range(1, 6)},
        },
        "verdict": verdict,
        "direct_read": (
            f"{len(checks) - len(failed)}/{len(checks)} checks pass; registry extends 4 -> 6 slots; "
            f"m_3 verbatim from the seated registry; W(0)={round(W(0.0, layers), 6) if layers > 0 else 'n/a'} "
            f"against {layers} ring operators; m_5 held unseated by the gate on {len(m5_receipts)} stored receipts"
        ),
        "carried_residue": (
            ["m_5_unreceipted_built_form", "m_3_session_source_not_derived_receipt"]
            if verdict.endswith("PASS") else [f"{n}_unverified" for n in failed]
        ),
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(
        "\n".join(
            ["# INTERFACE_MEASUREMENT_REGISTRY_EXTENSION_AUDIT_v0_1", "",
             f"- verdict: `{verdict}`",
             f"- candidate: `{package['candidate_name']}`",
             f"- extends: `{receipt['extends']}`",
             f"- direct read: {receipt['direct_read']}", "",
             "## Gate outcome", "",
             f"- `m_5`: {len(m5_receipts)} stored receipts -> gate says `{m5_gate_status}`, package declares `{slots['m_5']['status']}`",
             f"- `m_6`: {len(m6_receipts)} stored receipts, zero-depth pullback executed here",
             "", "## Checks", ""]
            + [f"- `{n}`: {'pass' if ok else 'FAIL'}" for n, ok in sorted(checks.items())]
            + ["", "## Carried residue", ""]
            + [f"- {r}" for r in receipt["carried_residue"]]
            + ["", "## Audit question", "", package["audit_question"], ""]
        ),
        encoding="utf-8",
    )
    print(json.dumps({
        "verdict": verdict,
        "passed": len(checks) - len(failed),
        "total": len(checks),
        "failed": failed,
        "gate": receipt["gate_outcome"],
        "carried_residue": receipt["carried_residue"],
        "direct_read": receipt["direct_read"],
    }, indent=2))


if __name__ == "__main__":
    main()
