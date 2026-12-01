from __future__ import annotations

"""Compact syndrome compilation for the resident Fin/Factorio cut.

The detailed ledgers remain the recovery ancestry.  This module emits the
small, current comparison a supervisor or person actually needs.  It never
changes the world and never treats a coordinate/generation change as evidence
that a candidate was bad.
"""

from typing import Any


def _inventory(observation: dict[str, Any]) -> dict[str, int]:
    return {
        str(row.get("name")): int(row.get("count") or 0)
        for row in observation.get("reservoir") or []
        if row.get("name")
    }


def compile_runtime_syndrome(
    observation: dict[str, Any],
    thought: dict[str, Any] | None,
    *,
    previous: dict[str, Any] | None = None,
    world_pending: bool = False,
    metabolic_pending: bool = False,
) -> dict[str, Any]:
    """Compare the live world, inferred plan, and prior frame.

    Actions are selected by syndrome class.  In particular, a changed world
    generation is a new physical frame that invalidates old coordinates; it is
    not a world refutation and must be handled by re-observation/rebasing.
    """

    thought = thought or {}
    plan = thought.get("recipe_flow_plan") or {}
    pressure = thought.get("pressure_receipt") or {}
    world_entities = observation.get("world_entities") or []
    live_units = {
        str(row.get("unit_number"))
        for row in world_entities
        if row.get("unit_number") is not None
    }
    authored = observation.get("authored_units") or {}
    stale_authored = sorted(
        int(unit) for unit in authored
        if str(unit) not in live_units
    )
    inventory = _inventory(observation)

    missing_machine_items: dict[str, dict[str, Any]] = {}
    for family in plan.get("families") or []:
        if int(family.get("unmet_machine_count") or 0) <= 0:
            continue
        machine_item = str(family.get("machine_item") or family.get("machine") or "")
        if not machine_item or inventory.get(machine_item, 0) > 0:
            continue
        row = missing_machine_items.setdefault(machine_item, {
            "item": machine_item,
            "required_by": [],
            "available": inventory.get(machine_item, 0),
        })
        row["required_by"].append(str(family.get("family_id") or family.get("output") or "unknown"))

    current_generation = int(observation.get("generation") or 0)
    previous_generation = (
        int(previous.get("world", {}).get("generation") or 0)
        if previous else current_generation
    )
    current_pressure = pressure.get("pressure_id") or thought.get("pressure_id")
    previous_pressure = previous.get("observer", {}).get("pressure_id") if previous else current_pressure
    generation_changed = previous is not None and current_generation != previous_generation
    pressure_changed = previous is not None and current_pressure != previous_pressure

    syndromes: list[dict[str, Any]] = []
    if generation_changed:
        syndromes.append({
            "kind": "WORLD_FRAME_CHANGED",
            "from_generation": previous_generation,
            "to_generation": current_generation,
            "action": "REOBSERVE_AND_REBASE_OPEN_COORDINATES",
            "training_authority": "NONE_CHANGE_ALONE_IS_NOT_ACTION_EVIDENCE",
        })
    if pressure_changed and not generation_changed:
        syndromes.append({
            "kind": "CAUSAL_PRESSURE_CHANGED_ON_STATIC_WORLD",
            "action": "GENERATE_FOR_NEW_CUT",
            "training_authority": "NONE_UNTIL_WORLD_POSTCONDITION",
        })
    if stale_authored:
        syndromes.append({
            "kind": "OWNERSHIP_WORLD_DIVERGENCE",
            "missing_unit_numbers": stale_authored,
            "action": "RECONCILE_OWNERSHIP_TO_AUTHORITATIVE_WORLD_AND_CARRY_REMOVAL",
            "training_authority": "NONE_PLAYER_OR_WORLD_REMOVAL_IS_NOT_CANDIDATE_EVIDENCE",
        })
    if missing_machine_items:
        syndromes.append({
            "kind": "MATERIAL_BOOTSTRAP_CUT",
            "missing_machine_items": sorted(missing_machine_items.values(), key=lambda row: row["item"]),
            "action": "EXPAND_CONSTRUCTION_RECIPE_OR_PLAYER_LIKE_BOOTSTRAP",
            "training_authority": "NONE_UNTIL_A_FACTORIO_ACTION_CLOSES",
        })
    for residue in plan.get("typed_residues") or []:
        syndromes.append({
            "kind": str(residue.get("kind") or "UNTYPED_RECIPE_RESIDUE"),
            "residue": residue,
            "action": "CARRY_AND_REGENERATE_WHEN_ITS_GROUND_CHANGES",
            "training_authority": "NONE_YIELD_IS_NOT_CAUSAL_SUCCESS",
        })
    if plan.get("requires_yield"):
        syndromes.append({
            "kind": "NO_ACTIONABLE_CANDIDATE",
            "action": (
                "RESOLVE_MATERIAL_BOOTSTRAP_CUT"
                if missing_machine_items else "CARRY_TYPED_UNMEETABLE_DEMAND"
            ),
            "training_authority": "NONE",
        })

    if world_pending:
        state = "WORLD_MATERIALIZATION_PENDING"
    elif metabolic_pending:
        state = "POSTCONDITION_PENDING"
    elif plan.get("requires_yield"):
        state = "BLOCKED_WITH_TYPED_RESIDUE"
    elif plan.get("next_family"):
        state = "ACTIONABLE"
    else:
        state = "OBSERVING"

    return {
        "schema": "fin-factorio-runtime-syndrome-v0.1",
        "state": state,
        "world": {
            "terminal_unit": observation.get("terminal_unit"),
            "tick": observation.get("tick"),
            "generation": current_generation,
            "entity_count": observation.get("entity_count"),
            "structure_count": len(observation.get("structures") or []),
            "pending_structures": observation.get("pending_structures"),
            "last_ferment": observation.get("last_ferment"),
            "live_authored_count": len(set(authored).intersection(live_units)),
            "ledger_authored_count": len(authored),
        },
        "observer": {
            "intent": thought.get("intent"),
            "pressure_id": current_pressure,
            "requires_yield": bool(plan.get("requires_yield")),
            "next_family": plan.get("next_family"),
            "world_pending": bool(world_pending),
            "metabolic_pending": bool(metabolic_pending),
        },
        "frame_change": {
            "world_generation_changed": generation_changed,
            "causal_pressure_changed": pressure_changed,
            "rule": "coordinates may be transformed passively; a changed physical frame invalidates old action coordinates but does not refute the action class",
        },
        "syndromes": syndromes,
        "next_actions": list(dict.fromkeys(str(row["action"]) for row in syndromes)),
    }

