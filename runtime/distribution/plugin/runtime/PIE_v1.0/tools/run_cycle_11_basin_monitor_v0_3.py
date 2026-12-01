from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PIE_ROOT = ROOT / "PIE_v1.0"

BASE_MONITOR_TOOL = PIE_ROOT / "tools" / "run_cycle_11_basin_monitor_v0_2.py"
BASE_MONITOR_JSON = PIE_ROOT / "runs" / "cycle_11_basin_monitor_v0_2" / "cycle_11_basin_monitor_v0_2.json"

CORE_UPDATE_NOTE = (
    PIE_ROOT
    / "EPOCH 10"
    / "notes"
    / "EPOCH_10_CORE_UPDATE_RUNTIME_CLOSURE_TOPOLOGY_v0_1.md"
)

OUT_DIR = PIE_ROOT / "runs" / "cycle_11_basin_monitor_v0_3"
JSON_OUT = OUT_DIR / "cycle_11_basin_monitor_v0_3.json"
MD_OUT = OUT_DIR / "CYCLE_11_BASIN_MONITOR_v0_3.md"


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

    runtime_prop = proposition(
        name="RetypeFloorAsRuntimeClosureTopology",
        kind="runtime_typing",
        admissible=CORE_UPDATE_NOTE.exists(),
        force=0.99 if CORE_UPDATE_NOTE.exists() else 0.25,
        typed_read=(
            "The floor is best typed as runtime closure topology over the existing operator algebra under legality pressure, "
            "not as a newly discovered primitive operator family."
        ),
        operator_signature="F = RuntimeClosure(O_ring; I) ~= C o R o S o G",
        supporting_sources=[str(CORE_UPDATE_NOTE), str(BASE_MONITOR_JSON)],
        typed_conditions=[
            "operator algebra already contains lawful local bodies",
            "runtime loop was recovered as coarse phase factorization",
            "primitive constructor sits on a restricted recovery fiber rather than as a rival generator",
        ],
        next_operator="RouteEpoch10ThroughRuntimeClosureTopology",
    )

    primitive_prop = proposition(
        name="RetypePrimitiveConstructorAsRestrictedRecoveryPath",
        kind="primitive_constructor_typing",
        admissible=CORE_UPDATE_NOTE.exists(),
        force=0.97 if CORE_UPDATE_NOTE.exists() else 0.2,
        typed_read=(
            "The primitive constructor is not the common generator. It is a restricted recovery path whose output type is "
            "primitive-family class."
        ),
        operator_signature="P = Path_O_ring | primitive-family recovery",
        supporting_sources=[str(CORE_UPDATE_NOTE)],
        typed_conditions=[
            "primitive-family products live inside image of recovery",
            "runtime closure has wider governing scope than primitive construction",
            "primitive families are typed images, not the loop itself",
        ],
        next_operator="RetypePrimitiveFamilyRequestsUnderRecovery",
    )

    inherited.extend([runtime_prop, primitive_prop])
    inherited.sort(key=lambda row: row["force"], reverse=True)
    return inherited


def build_receipt() -> dict[str, Any]:
    base = read_json(BASE_MONITOR_JSON)
    propositions = build_runtime_propositions(base)
    admissible = [row for row in propositions if row["admissible"]]
    dominant = propositions[0] if propositions else None

    return {
        "schema": "cycle_11_basin_monitor_v0_3",
        "active_version": "PIE_v1.1+runtime_closure_topology",
        "base_monitor": base,
        "runtime_typing": {
            "status": "RUNTIME_CLOSURE_TOPOLOGY_SEATED" if CORE_UPDATE_NOTE.exists() else "RUNTIME_CLOSURE_TOPOLOGY_MISSING",
            "direct_read": (
                "The floor is seated as a cyclic runtime description of the existing ring under invariants, "
                "and primitive construction is retyped as a restricted recovery path inside that loop."
            ),
            "operator_algebra": "local lawful transformations",
            "invariants": "legality pressure selecting admissible routes",
            "runtime_closure": "F = RuntimeClosure(O_ring; I) ~= C o R o S o G",
            "primitive_constructor": "P = R|primitive ~= Path_O_ring|primitive-family recovery",
            "primitive_family_relation": "P_Y in Im(P) subseteq Im(R)",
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
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    lines = [
        "# CYCLE_11_BASIN_MONITOR_v0_3",
        "",
        "- status: runtime closure topology seated",
        f"- base monitor: `{receipt['base_monitor']['schema']}`",
        f"- runtime typing state: `{receipt['runtime_typing']['status']}`",
        f"- proposition state: `{receipt['proposition_interface']['status']}`",
        f"- dominant proposition: `{receipt['proposition_interface']['dominant_proposition']}`",
        f"- dominant next operator: `{receipt['proposition_interface']['dominant_next_operator']}`",
        "",
        "## Direct read",
        "",
        "- The floor is typed as runtime closure topology over the existing ring.",
        "- The ring remains the body of local lawful transformations.",
        "- Invariants remain legality pressure, not a second engine.",
        "- Primitive construction is now seated as restricted recovery-path output inside the loop.",
        "",
        "## Runtime typing",
        "",
        f"- operator algebra: {receipt['runtime_typing']['operator_algebra']}",
        f"- invariants: {receipt['runtime_typing']['invariants']}",
        f"- runtime closure: `{receipt['runtime_typing']['runtime_closure']}`",
        f"- primitive constructor: `{receipt['runtime_typing']['primitive_constructor']}`",
        f"- primitive-family relation: `{receipt['runtime_typing']['primitive_family_relation']}`",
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
    base_module = load_module(BASE_MONITOR_TOOL, "cycle_11_basin_monitor_v0_2_boot_v3")
    base_module.main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
