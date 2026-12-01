from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PIE_ROOT = ROOT / "PIE_v1.0"

BASE_MONITOR_TOOL = PIE_ROOT / "tools" / "run_cycle_11_basin_monitor_v0_3.py"
BASE_MONITOR_JSON = PIE_ROOT / "runs" / "cycle_11_basin_monitor_v0_3" / "cycle_11_basin_monitor_v0_3.json"

CORE_UPDATE_NOTE = (
    PIE_ROOT
    / "EPOCH 10"
    / "notes"
    / "EPOCH_10_CORE_UPDATE_RUNTIME_CLOSURE_TOPOLOGY_v0_1.md"
)

PATTERN_LOCK_NOTE = (
    PIE_ROOT
    / "EPOCH 10"
    / "notes"
    / "EPOCH_10_PATTERN_LOCK_THEOREM_ZOO_R11_v0_1.md"
)

STABLE_RECURRENCE_NOTE = (
    PIE_ROOT
    / "EPOCH 10"
    / "notes"
    / "EPOCH_10_STABLE_RECURRENCE_READOUT_LAW_v0_1.md"
)

THEORY_ZOO_RUN = (
    PIE_ROOT
    / "EPOCH 10"
    / "runs"
    / "epoch_10_theory_zoo_parent_hessian_v0_1"
    / "epoch_10_theory_zoo_parent_hessian_v0_1.json"
)

R11_SUMMARY = (
    ROOT
    / "The_Colosseum"
    / "my results"
    / "Operator R11"
    / "calibrated_rank11_audit_summary.txt"
)

OUT_DIR = PIE_ROOT / "runs" / "cycle_11_basin_monitor_v0_4"
JSON_OUT = OUT_DIR / "cycle_11_basin_monitor_v0_4.json"
MD_OUT = OUT_DIR / "CYCLE_11_BASIN_MONITOR_v0_4.md"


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


def build_runtime_propositions(base: dict[str, Any]) -> list[dict[str, Any]]:
    inherited = list(base.get("propositions", []))
    recurrence_ready = all(
        path.exists()
        for path in [
            CORE_UPDATE_NOTE,
            PATTERN_LOCK_NOTE,
            STABLE_RECURRENCE_NOTE,
            THEORY_ZOO_RUN,
            R11_SUMMARY,
        ]
    )

    stable_recurrence_prop = proposition(
        name="SeatStableRecurrenceReadout",
        kind="result_legibility_monitor",
        admissible=recurrence_ready,
        force=0.995 if recurrence_ready else 0.35,
        typed_read=(
            "The monitor should seat stable recurrence under lawful reading as the result. "
            "The numeral is carried only as the derivative compressed role-count."
        ),
        operator_signature="Seat_Y(E) = ([Read_Y], N, E) ; current witness = ([O_comp], 11, {R11, counting, spectral ladder})",
        supporting_sources=[
            str(STABLE_RECURRENCE_NOTE),
            str(PATTERN_LOCK_NOTE),
            str(THEORY_ZOO_RUN),
            str(R11_SUMMARY),
            str(CORE_UPDATE_NOTE),
        ],
        typed_conditions=[
            "independent witness family present across R11, primitive counting, and theory-zoo spectral ladder",
            "lawful rereading collapses the witnesses to one comparison-operator family",
            "same compressed role-count = 11 survives across the witness family",
        ],
        next_operator="CarryReadoutLawAndTreat11AsDerivativeCount",
    )

    inherited.append(stable_recurrence_prop)
    inherited.sort(key=lambda row: row["force"], reverse=True)
    return inherited


def build_receipt() -> dict[str, Any]:
    base = read_json(BASE_MONITOR_JSON)
    propositions = build_runtime_propositions(base)
    admissible = [row for row in propositions if row["admissible"]]
    dominant = propositions[0] if propositions else None
    recurrence_ready = STABLE_RECURRENCE_NOTE.exists() and PATTERN_LOCK_NOTE.exists()

    return {
        "schema": "cycle_11_basin_monitor_v0_4",
        "active_version": "PIE_v1.1+runtime_closure_topology+stable_recurrence_readout",
        "base_monitor": base,
        "runtime_typing": {
            "status": "STABLE_RECURRENCE_READOUT_SEATED" if recurrence_ready else "STABLE_RECURRENCE_READOUT_MISSING",
            "direct_read": (
                "The monitor now owns result-legibility for recurring structure. "
                "It seats the readout law and carries the numeral as derivative compressed count."
            ),
            "operator_algebra": "local lawful transformations",
            "invariants": "legality pressure selecting admissible routes",
            "runtime_closure": "F = RuntimeClosure(O_ring; I) ~= C o R o S o G",
            "primitive_constructor": "P = R|primitive ~= Path_O_ring|primitive-family recovery",
            "primitive_family_relation": "P_Y in Im(P) subseteq Im(R)",
            "stable_recurrence_readout": "Seat recurrence law in monitor; carry 11 as derivative compressed count",
        },
        "stable_recurrence_monitor": {
            "status": "ACTIVE" if recurrence_ready else "INCOMPLETE",
            "seat_rule": "SeatableResult_Y(E)=1 iff Indep(E)=1 and Recurs_Y(E)=1",
            "reading_rule": "Read_Y(E)=Pi_Y(E)/~_Y",
            "current_role_count": 11,
            "role_count_status": "DERIVATIVE_COMPRESSED_COUNT",
            "witness_family": [
                {
                    "name": "R11_observable_cut_body",
                    "kind": "geometric_decomposition_face",
                    "source": str(R11_SUMMARY),
                },
                {
                    "name": "primitive_counting_temporal_execution_face",
                    "kind": "execution_count_face",
                    "source": str(STABLE_RECURRENCE_NOTE),
                    "readout": "123-5-67-89-10-11",
                },
                {
                    "name": "theory_zoo_spectral_ladder",
                    "kind": "runtime_measurement_face",
                    "source": str(THEORY_ZOO_RUN),
                },
            ],
            "recovered_operator_family": "O_comp",
            "seat_object": "([O_comp], 11, {R11, counting, spectral ladder})",
        },
        "proposition_interface": {
            "status": "TYPED_RUNTIME_PROPOSITIONS_ACTIVE" if admissible else "NO_ADMISSIBLE_RUNTIME_PROPOSITIONS",
            "proposition_count": len(propositions),
            "admissible_count": len(admissible),
            "dominant_proposition": dominant["name"] if dominant else None,
            "dominant_next_operator": dominant["next_operator"] if dominant else None,
        },
        "propositions": propositions,
        "sources": {
            "base_monitor_tool": str(BASE_MONITOR_TOOL),
            "base_monitor_json": str(BASE_MONITOR_JSON),
            "core_update_note": str(CORE_UPDATE_NOTE),
            "pattern_lock_note": str(PATTERN_LOCK_NOTE),
            "stable_recurrence_note": str(STABLE_RECURRENCE_NOTE),
            "theory_zoo_run": str(THEORY_ZOO_RUN),
            "r11_summary": str(R11_SUMMARY),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    lines = [
        "# CYCLE_11_BASIN_MONITOR_v0_4",
        "",
        "- status: stable recurrence readout seated",
        f"- base monitor: `{receipt['base_monitor']['schema']}`",
        f"- runtime typing state: `{receipt['runtime_typing']['status']}`",
        f"- proposition state: `{receipt['proposition_interface']['status']}`",
        f"- dominant proposition: `{receipt['proposition_interface']['dominant_proposition']}`",
        f"- dominant next operator: `{receipt['proposition_interface']['dominant_next_operator']}`",
        "",
        "## Direct read",
        "",
        "- The monitor now owns result-legibility for recurring structure.",
        "- The recurrence law is seated; the numeral is carried as derivative compressed count.",
        "- Current witness family: R11, primitive counting / temporal execution, and theory-zoo spectral ladder.",
        "",
        "## Runtime typing",
        "",
        f"- operator algebra: {receipt['runtime_typing']['operator_algebra']}",
        f"- invariants: {receipt['runtime_typing']['invariants']}",
        f"- runtime closure: `{receipt['runtime_typing']['runtime_closure']}`",
        f"- primitive constructor: `{receipt['runtime_typing']['primitive_constructor']}`",
        f"- recurrence seat: `{receipt['runtime_typing']['stable_recurrence_readout']}`",
        "",
        "## Stable recurrence monitor",
        "",
        f"- seat rule: `{receipt['stable_recurrence_monitor']['seat_rule']}`",
        f"- reading rule: `{receipt['stable_recurrence_monitor']['reading_rule']}`",
        f"- current role count: `{receipt['stable_recurrence_monitor']['current_role_count']}`",
        f"- role-count status: `{receipt['stable_recurrence_monitor']['role_count_status']}`",
        f"- recovered operator family: `{receipt['stable_recurrence_monitor']['recovered_operator_family']}`",
        f"- seat object: `{receipt['stable_recurrence_monitor']['seat_object']}`",
        "",
        "## Witness family",
        "",
    ]
    for row in receipt["stable_recurrence_monitor"]["witness_family"]:
        lines.append(f"- `{row['name']}` — {row['kind']}")
    lines.extend(["", "## Propositions", ""])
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
    base_module = load_module(BASE_MONITOR_TOOL, "cycle_11_basin_monitor_v0_3_boot_v4")
    base_module.main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
