from __future__ import annotations

import importlib.util
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


BASE_PATH = Path(__file__).with_name("run_pie_self_sort_v0_1.py")
OVERLAY_PATH = Path(__file__).with_name("PIE_SELF_SORT_EXECUTION_CONTRACT_v0_2.json")
SPEC = importlib.util.spec_from_file_location("pie_self_sort_v0_1_base", BASE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {BASE_PATH}")
BASE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BASE
SPEC.loader.exec_module(BASE)


ORIGINAL_LOAD_JSON = BASE.load_json
ORIGINAL_BASE_DECISION = BASE.base_decision


def load_json_with_contract_overlay(path: Path) -> dict[str, Any]:
    payload = ORIGINAL_LOAD_JSON(path)
    if path.resolve() != OVERLAY_PATH.resolve():
        return payload
    parent_path = BASE.PIE_ROOT / payload["parent_contract"]
    merged = ORIGINAL_LOAD_JSON(parent_path)
    for key, value in payload.items():
        if key not in {"schema", "parent_contract"}:
            merged[key] = value
    merged["schema"] = "pie_self_sort_execution_contract_v0_2"
    merged["parent_contract"] = payload["parent_contract"]
    return merged


def verify_active_bindings_with_bootstrap(contract: dict[str, Any]) -> dict[str, dict[str, Any]]:
    candidates = [
        contract.get("active_binding_manifest"),
        contract.get("bootstrap_active_binding_manifest"),
    ]
    manifest_path = next(
        (
            BASE.PIE_ROOT / candidate
            for candidate in candidates
            if candidate and (BASE.PIE_ROOT / candidate).is_file()
        ),
        None,
    )
    if manifest_path is None:
        return {}

    manifest = ORIGINAL_LOAD_JSON(manifest_path)
    bindings: dict[str, dict[str, Any]] = {}
    for item in manifest.get("bindings", []):
        target_text = Path(item["path"]).as_posix()
        target = BASE.PIE_ROOT / Path(item["path"])
        consumers: list[str] = []
        for consumer_text in item.get("verified_consumers", []):
            consumer = BASE.PIE_ROOT / Path(consumer_text)
            if not consumer.is_file():
                continue
            try:
                source = consumer.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError):
                continue
            if target_text in source or Path(target_text).name in source:
                consumers.append(Path(consumer_text).as_posix())
        if target.is_file() and consumers:
            bindings[target_text] = {
                "role": item["role"],
                "verified_consumers": sorted(consumers),
                "placement_consequence": item.get("placement_consequence"),
                "manifest_lineage": BASE.relative_text(manifest_path),
            }
    return bindings


def provenance_aware_decision(
    record: Any,
    contract: dict[str, Any],
    active_bindings: dict[str, dict[str, Any]],
    lawful_mirrors: set[str],
) -> Any:
    relocation = next(
        (
            item for item in contract.get("recovered_provenance_relocations", [])
            if item["source"] == record.path
        ),
        None,
    )
    if relocation is None:
        return ORIGINAL_BASE_DECISION(record, contract, active_bindings, lawful_mirrors)

    operative_class = record.sha256 or f"unhashed:{record.path}:{record.size}"
    return BASE.Decision(
        artifact=record.path,
        operative_class=operative_class,
        lineage=record.path,
        current_seat=record.current_seat,
        recovered_fiber=("repository_sort_audit_provenance_lineage",),
        pressure="compression",
        resolution_direction="UP",
        dispatch="MOVE",
        target_path=relocation["target"],
        witnesses=(
            "superseded conventional audit lineage",
            "shared version ancestry and internal consumers",
            "Theorem 8 preserves operative class separately from placement lineage",
            "Theorem 10 preserves the failed law as a recoverable descendant of the successor",
        ),
        residue=(),
    )


def executable_consumers(target: Any, records: list[Any]) -> list[str]:
    needles = {target.artifact, Path(target.artifact).name}
    consumers: list[str] = []
    for record in records:
        if record.path == target.artifact:
            continue
        if Path(record.path).suffix.lower() not in {".py", ".ps1"}:
            continue
        if record.size > 2 * 1024 * 1024:
            continue
        path = BASE.PIE_ROOT / Path(record.path)
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            continue
        if any(needle in text for needle in needles):
            consumers.append(record.path)
    return sorted(consumers)


def compose_coupled_provenance_moves(decisions: list[Any], records: list[Any]) -> list[Any]:
    occupied = {record.path for record in records}
    moving_sources = {
        decision.artifact
        for decision in decisions
        if decision.dispatch == "MOVE" and decision.target_path
    }
    targets: dict[str, list[str]] = defaultdict(list)
    for decision in decisions:
        if decision.dispatch == "MOVE" and decision.target_path:
            targets[decision.target_path].append(decision.artifact)

    composed = []
    for decision in decisions:
        if decision.dispatch != "MOVE" or decision.target_path is None:
            composed.append(decision)
            continue

        residue = list(decision.residue)
        witnesses = list(decision.witnesses)
        if decision.target_path in occupied:
            residue.append(f"target occupied:{decision.target_path}")
        if len(targets[decision.target_path]) > 1:
            residue.append(f"target collision:{decision.target_path}")

        consumers = executable_consumers(decision, records)
        external_consumers = [item for item in consumers if item not in moving_sources]
        internal_consumers = [item for item in consumers if item in moving_sources]
        witnesses.extend(f"transported_internal_consumer:{item}" for item in internal_consumers)
        if external_consumers:
            residue.append("external executable consumer transport is not in the compiled move")
            witnesses.extend(f"external_consumer:{item}" for item in external_consumers)

        if residue:
            composed.append(
                BASE.replace(
                    decision,
                    pressure="dependency" if external_consumers else "conflict",
                    resolution_direction="OUT",
                    dispatch="CARRY",
                    target_path=None,
                    witnesses=tuple(witnesses),
                    residue=tuple(residue),
                )
            )
        else:
            composed.append(BASE.replace(decision, witnesses=tuple(witnesses)))
    return composed


BASE.CONTRACT_PATH = OVERLAY_PATH
BASE.load_json = load_json_with_contract_overlay
BASE.verify_active_bindings = verify_active_bindings_with_bootstrap
BASE.base_decision = provenance_aware_decision
BASE.compose_decisions = compose_coupled_provenance_moves


if __name__ == "__main__":
    raise SystemExit(BASE.main())
