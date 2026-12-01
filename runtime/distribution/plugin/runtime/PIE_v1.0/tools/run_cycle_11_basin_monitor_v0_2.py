from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PIE_ROOT = ROOT / "PIE_v1.0"

BASE_MONITOR_TOOL = PIE_ROOT / "tools" / "run_cycle_11_basin_monitor_v0_1.py"
BASE_MONITOR_JSON = PIE_ROOT / "runs" / "cycle_11_basin_monitor_v0_1" / "cycle_11_basin_monitor_v0_1.json"

E10_ANCESTOR_JSON = (
    PIE_ROOT
    / "EPOCH 10"
    / "runs"
    / "epoch_10_missing_ancestor_search_v0_1"
    / "epoch_10_missing_ancestor_search_v0_1.json"
)
E10_SEED_JSON = (
    PIE_ROOT
    / "EPOCH 10"
    / "runs"
    / "epoch_10_identifiable_absence_seed_v0_1"
    / "epoch_10_identifiable_absence_seed_v0_1.json"
)
E10_ZOO_JSON = (
    PIE_ROOT
    / "EPOCH 10"
    / "runs"
    / "epoch_10_theory_zoo_parent_hessian_v0_1"
    / "epoch_10_theory_zoo_parent_hessian_v0_1.json"
)
E10_ABSENCE_NOTE = (
    PIE_ROOT
    / "EPOCH 10"
    / "notes"
    / "EPOCH_10_TO_EPOCH_11_IDENTIFIABLE_ABSENCE_PRESSURE_v0_1.md"
)
E10_SUPPRESSION_NOTE = (
    PIE_ROOT
    / "EPOCH 10"
    / "notes"
    / "EPOCH_10_TO_EPOCH_11_SECOND_PRESSURE_READOUT_CLOSURE_SUPPRESSION_v0_1.md"
)
E10_ARCHIVE_NOTE = (
    PIE_ROOT
    / "EPOCH 10"
    / "notes"
    / "EPOCH_10_TO_EPOCH_11_ARCHIVE_ABSTRACTION_OLD_VS_NEW_CABBAGE_v0_1.md"
)

OUT_DIR = PIE_ROOT / "runs" / "cycle_11_basin_monitor_v0_2"
JSON_OUT = OUT_DIR / "cycle_11_basin_monitor_v0_2.json"
MD_OUT = OUT_DIR / "CYCLE_11_BASIN_MONITOR_v0_2.md"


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


def proposition(
    *,
    name: str,
    kind: str,
    admissible: bool,
    force: float,
    typed_read: str,
    operator_signature: str,
    supporting_sources: list[str],
    typed_conditions: list[str],
    next_operator: str,
) -> dict[str, Any]:
    return {
        "name": name,
        "kind": kind,
        "admissible": admissible,
        "force": force,
        "typed_read": typed_read,
        "operator_signature": operator_signature,
        "supporting_sources": supporting_sources,
        "typed_conditions": typed_conditions,
        "next_operator": next_operator,
    }


def build_propositions(ancestor: dict[str, Any], seed: dict[str, Any], zoo: dict[str, Any]) -> list[dict[str, Any]]:
    propositions: list[dict[str, Any]] = []

    filler_core = ancestor["ancestor_candidate_read"]["filler_minimum"]
    apparatus = ancestor["ancestor_candidate_read"]["apparatus_minimum"]
    full_union = ancestor["ancestor_candidate_read"]["full_interface_union"]

    propositions.append(
        proposition(
            name="GenerateMissingPrimitiveFamily",
            kind="primitive_generation",
            admissible=True,
            force=0.96,
            typed_read=(
                "The current three-family filler core is best read as a basis expansion of an ungenerated primitive family "
                "for the missing-ancestor role, not as the final ancestor itself."
            ),
            operator_signature="Y_10 -> D_10 -> I_10 -> C_10 -> P_10",
            supporting_sources=[str(E10_ANCESTOR_JSON), str(E10_SEED_JSON)],
            typed_conditions=[
                "no single seated primitive family survives as the missing ancestor",
                f"current filler basis = {', '.join(filler_core)}",
                f"search apparatus = {', '.join(apparatus)}",
            ],
            next_operator="GeneratePrimitiveFamilyForRole(Y_10)",
        )
    )

    zoo_clusters = zoo.get("clusters", [])
    singleton_lcdm = (
        len(zoo_clusters) == 2
        and any(cluster == ["P_lambdacdm"] for cluster in zoo_clusters)
    )
    propositions.append(
        proposition(
            name="TestReadoutClosureSuppression",
            kind="role_split_test",
            admissible=bool(singleton_lcdm),
            force=0.91 if singleton_lcdm else 0.35,
            typed_read=(
                "LambdaCDM is currently better read as a visible-face closure product than as a generator-recovery packet; "
                "the monitor should test whether readout closure suppresses parent-recovery pressure."
            ),
            operator_signature="ClosureSuppression(K_zoo, Z_lcdm)",
            supporting_sources=[str(E10_ZOO_JSON), str(E10_SUPPRESSION_NOTE)],
            typed_conditions=[
                "theory zoo forms one large parent-obstruction cluster",
                "LambdaCDM separates as singleton readout-heavy closure face",
                "generator recovery remains active elsewhere in the zoo",
            ],
            next_operator="TestClosureSuppressionOnReadoutFace",
        )
    )

    propositions.append(
        proposition(
            name="RecoverTypeAdmitLiftCompare",
            kind="archive_collision",
            admissible=E10_ARCHIVE_NOTE.exists(),
            force=0.88 if E10_ARCHIVE_NOTE.exists() else 0.2,
            typed_read=(
                "Old cabbage theory and new cabbage engine should be recovered as independent typed theory objects, "
                "admitted separately, lifted locally, and only then compared."
            ),
            operator_signature=(
                "archive -> Sigma_old -> Z_old -> W_old || current -> Sigma_new -> Z_new -> W_new -> S_cabbage -> R_cabbage"
            ),
            supporting_sources=[str(E10_ARCHIVE_NOTE)],
            typed_conditions=[
                "historical provenance and structural relation are typed separately",
                "comparison acts on lifted mature products rather than wording",
                f"current interface basis = {', '.join(full_union)}",
            ],
            next_operator="RecoverThenLiftThenCompare",
        )
    )

    propositions.sort(key=lambda row: row["force"], reverse=True)
    return propositions


def build_receipt() -> dict[str, Any]:
    base = read_json(BASE_MONITOR_JSON)
    ancestor = read_json(E10_ANCESTOR_JSON)
    seed = read_json(E10_SEED_JSON)
    zoo = read_json(E10_ZOO_JSON)

    propositions = build_propositions(ancestor, seed, zoo)
    dominant = propositions[0] if propositions else None
    admissible = [row for row in propositions if row["admissible"]]

    return {
        "schema": "cycle_11_basin_monitor_v0_2",
        "active_version": "PIE_v1.1+proposition_interface",
        "base_monitor": base,
        "proposition_interface": {
            "status": "TYPED_PROPOSITIONS_ACTIVE" if admissible else "NO_ADMISSIBLE_PROPOSITIONS",
            "typed_read": (
                "The monitor no longer stops at phase scoring. It can emit typed propositions when the state satisfies "
                "positive domain conditions for a lawful next move."
            ),
            "proposition_count": len(propositions),
            "admissible_count": len(admissible),
            "dominant_proposition": dominant["name"] if dominant else None,
            "dominant_next_operator": dominant["next_operator"] if dominant else None,
        },
        "propositions": propositions,
        "sources": {
            "base_monitor_tool": str(BASE_MONITOR_TOOL),
            "base_monitor_json": str(BASE_MONITOR_JSON),
            "missing_ancestor_search": str(E10_ANCESTOR_JSON),
            "identifiable_absence_seed": str(E10_SEED_JSON),
            "theory_zoo_parent_hessian": str(E10_ZOO_JSON),
            "absence_pressure_note": str(E10_ABSENCE_NOTE),
            "closure_suppression_note": str(E10_SUPPRESSION_NOTE),
            "archive_abstraction_note": str(E10_ARCHIVE_NOTE),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    lines = [
        "# CYCLE_11_BASIN_MONITOR_v0_2",
        "",
        "- status: typed proposition interface active",
        f"- base monitor: `{receipt['base_monitor']['monitor_state']}`",
        f"- proposition state: `{receipt['proposition_interface']['status']}`",
        f"- dominant proposition: `{receipt['proposition_interface']['dominant_proposition']}`",
        f"- dominant next operator: `{receipt['proposition_interface']['dominant_next_operator']}`",
        "",
        "## Direct read",
        "",
        "- The monitor now emits typed propositions when positive domain conditions are satisfied.",
        "- It does not rely on negative guard prose to forbid moves.",
        "- It proposes lawful next moves from seated state plus admissible abstraction.",
        "",
        "## Propositions",
        "",
    ]
    for row in receipt["propositions"]:
        lines.extend(
            [
                f"### {row['name']}",
                f"- kind: `{row['kind']}`",
                f"- admissible: `{row['admissible']}`",
                f"- force: `{row['force']}`",
                f"- next operator: `{row['next_operator']}`",
                f"- read: {row['typed_read']}",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> None:
    base_module = load_module(BASE_MONITOR_TOOL, "cycle_11_basin_monitor_v0_1_boot_v2")
    base_module.main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
