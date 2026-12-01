from __future__ import annotations

import importlib.util
import sys
from collections import defaultdict
from pathlib import Path


BASE_PATH = Path(__file__).with_name("run_pie_self_sort_v0_2.py")
OVERLAY_PATH = Path(__file__).with_name("PIE_SELF_SORT_EXECUTION_CONTRACT_v0_4.json")
SPEC = importlib.util.spec_from_file_location("pie_self_sort_v0_2_seated_transport", BASE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {BASE_PATH}")
LAYER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = LAYER
SPEC.loader.exec_module(LAYER)


LAYER.OVERLAY_PATH = OVERLAY_PATH
LAYER.BASE.CONTRACT_PATH = OVERLAY_PATH


def compose_with_seated_coupled_descendants(decisions, records):
    contract = LAYER.load_json_with_contract_overlay(OVERLAY_PATH)
    transported_prefixes = tuple(contract.get("transported_consumer_prefixes", []))
    occupied = {record.path for record in records}
    moving_sources = {
        decision.artifact
        for decision in decisions
        if decision.dispatch == "MOVE" and decision.target_path
    }
    targets = defaultdict(list)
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

        consumers = LAYER.executable_consumers(decision, records)
        transported = [
            item for item in consumers
            if item in moving_sources or item.startswith(transported_prefixes)
        ]
        external = [item for item in consumers if item not in transported]
        witnesses.extend(f"transported_consumer:{item}" for item in transported)
        if external:
            residue.append("external executable consumer transport is not in the compiled move")
            witnesses.extend(f"external_consumer:{item}" for item in external)

        if residue:
            composed.append(
                LAYER.BASE.replace(
                    decision,
                    pressure="dependency" if external else "conflict",
                    resolution_direction="OUT",
                    dispatch="CARRY",
                    target_path=None,
                    witnesses=tuple(witnesses),
                    residue=tuple(residue),
                )
            )
        else:
            composed.append(LAYER.BASE.replace(decision, witnesses=tuple(witnesses)))
    return composed


LAYER.BASE.compose_decisions = compose_with_seated_coupled_descendants


if __name__ == "__main__":
    raise SystemExit(LAYER.BASE.main())
