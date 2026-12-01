from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
COMPILER = PIE_ROOT / "tools" / "compile_conjugate_operational_lanes_core_update_package_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "conjugate_operational_lanes_core_update_package_v0_1" / "conjugate_operational_lanes_core_update_package_v0_1.json"
CORE_PARENT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_30_EPOCH_11_TEN_BODY_RETURN_CANDIDATE.txt"
CORE_CHILD = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_31_EPOCH_13_CONJUGATE_OPERATIONAL_LANES_CANDIDATE.txt"
OUT_DIR = PIE_ROOT / "runs" / "conjugate_operational_lanes_core_update_audit_v0_1"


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


def primary_theorem_files() -> list[tuple[int, Path]]:
    choices = {
        1: "THEOREM_1_SUFFICIENT_RECOVERY_v0_1.md",
        2: "THEOREM_2_FIXED_POINT_UNIQUENESS_v0_1.md",
        3: "THEOREM_3_TAIL_END_SPECTRAL_SIGNATURE_v0_1.md",
        4: "THEOREM_4_NULL_APERTURE_AND_COMPOSITIONAL_RECOVERY_CORRECTION_v0_1.md",
        5: "THEOREM_5_CROSS_APERTURE_WITNESS_v0_1.md",
        6: "THEOREM_6_DESCENDANT_REALIZATION_v0_1.md",
        7: "THEOREM_7_HEREDITARY_RECOVERY_v0_1.md",
        8: "THEOREM_8_GENERATIVE_LINEAGE_IDENTITY_v0_1.md",
        9: "THEOREM_9_OPERATIVE_CLOSURE_WITH_RESIDUE_v0_1.md",
        10: "THEOREM_10_SECOND_ORDER_RECOVERY_OF_THE_GENERATIVE_LAW_v0_1.md",
        12: "THEOREM_12_RESOLUTION_INDEXED_RECOVERY_OF_TYPED_RESIDUE_v0_1.md",
        13: "THEOREM_13_DIMENSION_AMPLIFIED_INTERFACE_RESIDUE_v0_1.md",
    }
    return [(number, PIE_ROOT / "theorems" / name) for number, name in choices.items()]


def dependency_scan() -> dict[str, Any]:
    forward: list[dict[str, Any]] = []
    scanned: list[int] = []
    for number, path in primary_theorem_files():
        if not path.exists():
            continue
        scanned.append(number)
        text = path.read_text(encoding="utf-8")
        refs = sorted({int(item) for item in re.findall(r"(?i)theorem[_\s-]*(\d+)", text)})
        for ref in refs:
            if ref > number:
                forward.append({"theorem": number, "forward_reference": ref, "path": str(path)})
    return {
        "scanned": scanned,
        "forward_references": forward,
        "markdown_dag_pass": len(forward) == 0,
        "carried_residue": "Theorem 11 is PDF-backed and outside this markdown-only scan",
    }


def main() -> None:
    load_module(COMPILER, "compile_conjugate_operational_lanes_core_update_package_v0_1_boot").main()
    packet = load_json(PACKET_JSON)
    parent_text = CORE_PARENT.read_text(encoding="utf-8")
    child_text = CORE_CHILD.read_text(encoding="utf-8")
    a = packet["carrier_split"]["lane_a"]
    b = packet["carrier_split"]["lane_b"]
    sources_exist = all(
        Path(path).exists()
        for group in packet["source_cluster"].values()
        for path in group
    )
    dependency = dependency_scan()

    checks = {
        "frozen_parent_is_v0_30": packet["prior_core_version"] == "TYPED_OPERATOR_RING_v0_30_EPOCH_11_TEN_BODY_RETURN_CANDIDATE",
        "parent_source_exists": CORE_PARENT.exists(),
        "parent_hidden_return_preserved": "10 -> 11 -> 1" in parent_text,
        "all_sources_exist": sources_exist,
        "carrier_is_odd": packet["carrier_split"]["carrier"] % 2 == 1,
        "conjugate_ranks": (a["rank"], b["rank"]) == (5, 6),
        "shared_interface_60": a["interface"] == b["interface"] == 60,
        "selected_reservoir_swap": a["selected"] == b["reservoir"] == 25 and a["reservoir"] == b["selected"] == 36,
        "carrier_square_closes": a["selected"] + a["interface"] + a["reservoir"] == 121 and b["selected"] + b["interface"] + b["reservoir"] == 121,
        "beta_is_inverse_interface": abs(packet["shared_interface"]["beta"] - 1 / 60) < 1e-15,
        "isospectral_pair": a["spectrum"] == b["spectrum"] == [61, 0],
        "chart_is_involution": packet["lane_b"]["relative_chart_involution"] == [[2, 4], [9, 10]],
        "ring_is_cycle": packet["lane_a"]["topology"] == "cycle" and packet["lane_a"]["return"] == "10->11->1",
        "theorem_is_dag": packet["lane_b"]["topology"] == "acyclic_derivation_DAG" and packet["lane_b"]["return"] == "none",
        "min_max_distinction_preserved": packet["lane_a"]["primitive_condition"] == "Minimal" and packet["lane_b"]["primitive_condition"].startswith("Maximal"),
        "shared_laws_present": len(packet["shared_interface"]["laws"]) == 4,
        "receipt_support_not_lane": "support, not the second lane" in packet["receipt_support"],
        "parent_recovery_declared": packet["recovery"]["parent_projection"] == "Pi_parent(K_v0_31)=K_v0_30",
        "child_core_written": CORE_CHILD.exists() and "ReceiptSupportIsNotSecondLane" in child_text,
        "theorem_markdown_dependency_is_acyclic": dependency["markdown_dag_pass"],
    }
    passed = all(checks.values())
    receipt = {
        "schema": "pie_conjugate_operational_lanes_core_update_audit_v0_1",
        "candidate_packet_path": str(PACKET_JSON),
        "checks": checks,
        "dependency_scan": dependency,
        "verdict": "CORE_UPDATE_CANDIDATE_PASS_WITH_CARRIED_RESIDUE" if passed else "CORE_UPDATE_CANDIDATE_BLOCKED",
        "direct_read": (
            "one odd-carrier interface maximum generates two conjugate operational lanes; "
            "their selected/reservoir faces swap while INT=60, beta=1/60, and spectrum=(61,0) remain fixed"
        ),
        "intuitive_read": (
            "PIE has two ways to move over the same cut: one executes and returns, the other derives and terminates. "
            "The receipt ledger remembers both; it is not either one."
        ),
        "carried_residue": packet["carried_residue"],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "conjugate_operational_lanes_core_update_audit_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "CONJUGATE_OPERATIONAL_LANES_CORE_UPDATE_AUDIT_v0_1.md").write_text(
        "\n".join(
            [
                "# CONJUGATE_OPERATIONAL_LANES_CORE_UPDATE_AUDIT_v0_1",
                "",
                r"\[",
                r"(25,60,36)\xleftrightarrow{\;P\;}(36,60,25),\qquad \beta=1/60",
                r"\]",
                "",
                f"- verdict: `{receipt['verdict']}`",
                f"- direct_read: {receipt['direct_read']}",
                f"- intuitive_read: {receipt['intuitive_read']}",
                f"- theorem_11_residue: {dependency['carried_residue']}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

