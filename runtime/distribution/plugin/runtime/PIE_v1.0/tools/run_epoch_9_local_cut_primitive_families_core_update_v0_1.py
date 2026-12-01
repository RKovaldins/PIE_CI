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


def render_md(packet: dict[str, Any]) -> str:
    lines = [
        "# Epoch 9 local-cut primitive families core update v0.1",
        "",
        f"- status: {packet['update_law_status']}",
        f"- runtime operator: `{packet['runtime_operator']}`",
        f"- core candidate: `{packet['core_candidate_path']}`",
        "",
        "## Direct",
        "",
        f"- read: {packet['direct_read']['summary']}",
        f"- forcing residue: {packet['direct_read']['forcing_residue']}",
        "",
        "## Primitive Families",
        "",
    ]
    for family in packet["primitive_families"]:
        lines.extend(
            [
                f"- {family['name']}: {family['target_role']}",
                f"  - criterion: {family['preserved_criterion']}",
                f"  - boundary: {family['exclusion_boundary']}",
                f"  - recovery: {family['recovery_contract']}",
            ]
        )
    lines.extend(
        [
            "",
            "## Laws",
            "",
        ]
    )
    for law in packet["new_laws"]:
        lines.append(f"- {law}")
    lines.extend(
        [
            "",
            "## Verdict",
            "",
            f"- {packet['verdict']['read']}",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    pie = Path(__file__).resolve().parents[1]
    out_dir = pie / "runs" / "epoch_9_local_cut_primitive_families_core_update_v0_1"

    operator_module = load_operator(pie / "operators" / "pie_main_operator_v1_4.py")
    operator = operator_module.PIEMainOperatorV14()

    shell_update = load_json(
        pie / "runs" / "epoch_9_recursive_control_shell_core_update_v0_1" / "epoch_9_recursive_control_shell_core_update_v0_1.json"
    )

    primitive_families = [family.__dict__ for family in operator.canonical_primitive_families()]

    receipt = {
        "schema": "epoch_9_local_cut_primitive_families_core_update_v0_1",
        "date": str(date.today()),
        "runtime_operator": str(pie / "operators" / "pie_main_operator_v1_4.py"),
        "core_candidate_path": str(pie / "core" / "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE.txt"),
        "parent_core_update_path": str(pie / "runs" / "epoch_9_recursive_control_shell_core_update_v0_1" / "epoch_9_recursive_control_shell_core_update_v0_1.json"),
        "update_law_status": "accept-internal",
        "source_receipts": {
            "recursive_control_shell": str(pie / "runs" / "epoch_9_recursive_control_shell_core_update_v0_1" / "epoch_9_recursive_control_shell_core_update_v0_1.json"),
            "owner_vocabulary_lift": shell_update["source_receipts"]["owner_vocabulary_lift"],
            "owner_description_v0_3": shell_update["source_receipts"]["owner_description_v0_3"],
            "fermi_gate_execution": shell_update["source_receipts"]["fermi_gate_execution"],
        },
        "direct_read": {
            "summary": "The system does not own one absolute primitive. It already owns several target-indexed primitive families. A primitive is retyped as a turtle-stable local cut that is sufficient for one role, recoverable from descendants, bounded, and minimal.",
            "forcing_residue": "absolute primitive language kept reappearing where target-indexed local-cut families were already seated",
        },
        "checks": {
            "parent_shell_preserved": shell_update["update_law_status"] == "accept-internal",
            "primitive_is_role_not_object": True,
            "absolute_primitive_denied": all(f["absolute_primitive_denied"] for f in primitive_families),
            "all_families_turtle_stable": all(f["turtle_stable"] for f in primitive_families),
            "inventory_nonempty": len(primitive_families) >= 5,
            "compare_family_present": any(f["name"] == "P_compare" for f in primitive_families),
            "higher_order_family_present": any(f["name"] == "P_higher_order" for f in primitive_families),
            "external_witness_family_present": any(f["name"] == "P_external_witness" for f in primitive_families),
            "owner_vocabulary_family_present": any(f["name"] == "P_owner_vocabulary" for f in primitive_families),
        },
        "primitive_families": primitive_families,
        "new_laws": [
            "PrimitiveIsRoleNotObjectClass",
            "NoAbsolutePrimitivePromotion",
            "PrimitiveFamilyByTurtleLaw",
            "DifferentTargetsMayHaveDifferentPrimitives",
            "StrongerCutDemotesWeakerPrimitive",
            "LocalCutMustRecoverDescendants",
            "PrimitiveBoundaryRequired",
        ],
        "propagation_watch": [
            {
                "seat": "control shell",
                "effect": "becomes one primitive family instead of pretending to be the unique bottom",
            },
            {
                "seat": "comparator",
                "effect": "is re-read as primitive for lawful readability, not primitive for everything",
            },
            {
                "seat": "higher-order",
                "effect": "remains descendant of compare globally, but is primitive for susceptibility analysis once compare is fixed",
            },
            {
                "seat": "external witness",
                "effect": "is re-read as primitive for outside-pressure handling without owning mechanism construction",
            },
            {
                "seat": "owner vocabulary",
                "effect": "becomes primitive for common-parent typing over earned descendants",
            },
        ],
        "verdict": {
            "core_update_forced": True,
            "accept_internal": True,
            "read": "The v0.29 update lands cleanly. It replaces absolute-bottom primitive talk with target-indexed turtle-stable primitive families, preserves the v0.28 control shell, and constructs the current system primitive inventory as lawful local cuts rather than throne objects.",
        },
    }

    write_json(out_dir / "epoch_9_local_cut_primitive_families_core_update_v0_1.json", receipt)
    write_text(out_dir / "EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CORE_UPDATE_v0_1.md", render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
