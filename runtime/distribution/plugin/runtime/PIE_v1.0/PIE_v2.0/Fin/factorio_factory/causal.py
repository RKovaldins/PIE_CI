from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .curvature_energy import spatial_tears


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "factorio_factory_v0_1"
STATE_PATH = RUN_DIR / "causal-monitor-state.json"
TRANSITIONS_PATH = RUN_DIR / "causal-transitions.jsonl"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _append(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(_canonical(value) + "\n")


def recipe_depths(catalog: dict[str, Any]) -> dict[str, int]:
    """Minimum enabled-recipe depth from a raw resource to each product."""
    raw = {str(row.get("name")) for row in catalog.get("resources") or [] if row.get("name")}
    depths = {name: 0 for name in raw}
    recipes = [row for row in catalog.get("recipes") or [] if row.get("enabled")]
    for _ in range(max(1, len(recipes))):
        changed = False
        for recipe in recipes:
            ingredients = [
                str(row.get("name")) for row in recipe.get("ingredients") or []
                if row.get("name") and str(row.get("type") or "item") == "item"
            ]
            if ingredients and not all(name in depths for name in ingredients):
                continue
            depth = 1 + max((depths.get(name, 0) for name in ingredients), default=0)
            for product in recipe.get("products") or []:
                if str(product.get("type") or "item") != "item" or not product.get("name"):
                    continue
                name = str(product["name"])
                if name not in depths or depth < depths[name]:
                    depths[name] = depth
                    changed = True
        if not changed:
            break
    return depths


def _add_contents(target: dict[str, float], rows: list[dict[str, Any]], amount_key: str = "count") -> None:
    for row in rows:
        name = row.get("name")
        if name:
            target[str(name)] = target.get(str(name), 0.0) + float(row.get(amount_key) or 0.0)


def snapshot(observation: dict[str, Any], catalog: dict[str, Any]) -> dict[str, Any]:
    depths = recipe_depths(catalog)
    inventory: dict[str, float] = {}
    belts: dict[str, float] = {}
    fluids: dict[str, float] = {}
    entities: dict[str, dict[str, Any]] = {}
    ownership = observation.get("authored_units") or {}
    status_counts: dict[str, int] = {}
    for entity in observation.get("world_entities") or []:
        unit = str(entity.get("unit_number"))
        entity_inventory: dict[str, float] = {}
        _add_contents(entity_inventory, entity.get("inventories") or [])
        for name, count in entity_inventory.items():
            inventory[name] = inventory.get(name, 0.0) + count
        entity_belts: dict[str, float] = {}
        for line in entity.get("transport_lines") or []:
            _add_contents(entity_belts, line.get("contents") or [])
        for name, count in entity_belts.items():
            belts[name] = belts.get(name, 0.0) + count
        _add_contents(fluids, entity.get("fluids") or [], "amount")
        products = [str(row.get("name")) for row in entity.get("recipe_products") or [] if row.get("name")]
        product_depth = max((depths.get(name, 1) for name in products), default=1)
        status = str(entity.get("status"))
        status_counts[status] = status_counts.get(status, 0) + 1
        entities[unit] = {
            "name": entity.get("name"),
            "type": entity.get("type"),
            "position": entity.get("position"),
            "direction": int(entity.get("direction") or 0),
            "recipe": entity.get("recipe"),
            "recipe_products": [str(row.get("name")) for row in entity.get("recipe_products") or [] if row.get("name")],
            "recipe_ingredients": [
                {"name": row.get("name"), "amount": float(row.get("amount") or 0.0), "type": row.get("type") or "item"}
                for row in entity.get("recipe_ingredients") or [] if row.get("name")
            ],
            "products_finished": float(entity.get("products_finished") or 0.0),
            "product_depth": product_depth,
            "mining_progress": float(entity.get("mining_progress") or 0.0),
            "source_resource": entity.get("source_resource"),
            "energy": float(entity.get("energy") or 0.0),
            "status_name": entity.get("status_name"),
            "inventory_contents": entity_inventory,
            "belt_contents": entity_belts,
            "fluid_contents": {
                str(row.get("name")): float(row.get("amount") or 0.0)
                for row in entity.get("fluids") or [] if row.get("name")
            },
            "owner_proposal_id": (ownership.get(unit) or {}).get("proposal_id"),
        }
    research = catalog.get("research") or {}
    return {
        "tick": int(observation.get("tick") or 0),
        "generation": int(observation.get("generation") or 0),
        "entity_count": int(observation.get("entity_count") or len(entities)),
        "structure_count": len(observation.get("structures") or []),
        "predestined_edge_count": int(observation.get("predestined_edge_count") or 0),
        "carrier_flux": float(observation.get("carrier_flux") or 0.0),
        "pending_structures": int(observation.get("pending_structures") or 0),
        "flow": float(sum(float(row.get("flow_items") or 0.0) for row in observation.get("structures") or [])),
        "entities": entities,
        "topology_edges": [
            {
                "from": str(row.get("from")),
                "to": str(row.get("to")),
                "kind": row.get("kind"),
            }
            for row in observation.get("topology_edges") or []
            if row.get("from") is not None and row.get("to") is not None
        ],
        "item_depths": depths,
        "inventory_contents": inventory,
        "belt_contents": belts,
        "fluid_contents": fluids,
        "resource_amount": sum(float(row.get("amount") or 0.0) for row in catalog.get("resources") or []),
        "research": {"current": research.get("current"), "progress": float(research.get("progress") or 0.0)},
        "status_counts": status_counts,
        "last_ferment": observation.get("last_ferment"),
    }


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    elapsed_ticks = max(1, int(after["tick"]) - int(before["tick"]))
    seconds = elapsed_ticks / 60.0
    completed = 0.0
    weighted = 0.0
    proposal_credit: dict[str, dict[str, Any]] = {}

    def credit_row(proposal_id: str) -> dict[str, Any]:
        return proposal_credit.setdefault(str(proposal_id), {
            "completed_crafts": 0.0,
            "depth_weighted_crafts": 0.0,
            "material_stock_gain": 0.0,
            "depth_weighted_material_gain": 0.0,
            "material_stock_loss": 0.0,
            "items_gained": {},
            "progress_units": [],
            "causal_component_units": [],
            "causal_cells": [],
            "units": [],
        })
    for unit, current in after.get("entities", {}).items():
        previous = (before.get("entities") or {}).get(unit) or {}
        delta = max(0.0, float(current.get("products_finished") or 0.0) - float(previous.get("products_finished") or 0.0))
        if delta <= 0:
            continue
        depth = float(current.get("product_depth") or 1.0)
        completed += delta
        weighted += delta * depth
        proposal_id = current.get("owner_proposal_id")
        if proposal_id:
            row = credit_row(str(proposal_id))
            row["completed_crafts"] += delta
            row["depth_weighted_crafts"] += delta * depth
            row["units"].append(int(unit))

    def owned_stock(state: dict[str, Any]) -> dict[str, dict[str, float]]:
        result: dict[str, dict[str, float]] = {}
        for entity in (state.get("entities") or {}).values():
            proposal_id = entity.get("owner_proposal_id")
            if not proposal_id:
                continue
            stock = result.setdefault(str(proposal_id), {})
            for surface in ("inventory_contents", "belt_contents"):
                for name, count in (entity.get(surface) or {}).items():
                    stock[str(name)] = stock.get(str(name), 0.0) + float(count or 0.0)
        return result

    before_stock = owned_stock(before)
    after_stock = owned_stock(after)
    progress_units: dict[str, set[str]] = {}
    for unit, current in (after.get("entities") or {}).items():
        proposal_id = current.get("owner_proposal_id")
        if not proposal_id:
            continue
        previous = (before.get("entities") or {}).get(unit) or {}
        current_total = sum(
            float(value)
            for surface in ("inventory_contents", "belt_contents")
            for value in (current.get(surface) or {}).values()
        )
        previous_total = sum(
            float(value)
            for surface in ("inventory_contents", "belt_contents")
            for value in (previous.get(surface) or {}).values()
        )
        if current_total > previous_total + 1e-9:
            progress_units.setdefault(str(proposal_id), set()).add(str(unit))

    item_depths = after.get("item_depths") or {}
    for proposal_id in sorted(set(before_stock) | set(after_stock)):
        row = credit_row(proposal_id)
        names = set(before_stock.get(proposal_id) or {}) | set(after_stock.get(proposal_id) or {})
        for name in sorted(names):
            delta = float((after_stock.get(proposal_id) or {}).get(name, 0.0)) - float(
                (before_stock.get(proposal_id) or {}).get(name, 0.0)
            )
            if delta > 1e-9:
                row["material_stock_gain"] += delta
                row["depth_weighted_material_gain"] += delta * (1.0 + float(item_depths.get(name, 0.0)))
                row["items_gained"][name] = delta
            elif delta < -1e-9:
                row["material_stock_loss"] += -delta

    # Recover the actual proposal-owned interaction component around every
    # cell whose stock increased. This is the smallest world witness that may
    # be taught back to the action language; disconnected cells in the same
    # blueprint receive no borrowed credit.
    adjacency: dict[str, set[str]] = {}
    for edge in after.get("topology_edges") or []:
        left, right = str(edge.get("from")), str(edge.get("to"))
        adjacency.setdefault(left, set()).add(right)
        adjacency.setdefault(right, set()).add(left)
    after_entities = after.get("entities") or {}
    for proposal_id, seeds in progress_units.items():
        members = {
            str(unit) for unit, entity in after_entities.items()
            if str(entity.get("owner_proposal_id") or "") == proposal_id
        }
        component = set(seeds)
        frontier = list(seeds)
        while frontier:
            unit = frontier.pop()
            for neighbor in adjacency.get(unit, set()):
                if neighbor in members and neighbor not in component:
                    component.add(neighbor)
                    frontier.append(neighbor)
        row = credit_row(proposal_id)
        row["progress_units"] = sorted(int(unit) for unit in seeds)
        row["causal_component_units"] = sorted(int(unit) for unit in component)
        row["causal_cells"] = [
            {
                "entity_name": after_entities[unit].get("name"),
                "position": after_entities[unit].get("position"),
                "direction": int(after_entities[unit].get("direction") or 0),
                **({"recipe": after_entities[unit]["recipe"]} if after_entities[unit].get("recipe") else {}),
            }
            for unit in sorted(component, key=int)
        ]
    resource_delta = float(after.get("resource_amount") or 0.0) - float(before.get("resource_amount") or 0.0)
    research_before = before.get("research") or {}
    research_after = after.get("research") or {}
    research_delta = 0.0
    if research_before.get("current") == research_after.get("current"):
        research_delta = float(research_after.get("progress") or 0.0) - float(research_before.get("progress") or 0.0)
    belt_before = sum(float(value) for value in (before.get("belt_contents") or {}).values())
    belt_after = sum(float(value) for value in (after.get("belt_contents") or {}).values())
    evidence = []
    if completed > 0:
        evidence.append("RECIPE_OUTPUT_OBSERVED")
    if resource_delta < 0:
        evidence.append("RESOURCE_EXTRACTION_OBSERVED")
    if any(float(row.get("material_stock_gain") or 0.0) > 0 for row in proposal_credit.values()):
        evidence.append("PROPOSAL_MATERIAL_GAIN_OBSERVED")
    if belt_before != belt_after:
        evidence.append("TRANSPORT_STATE_CHANGED")
    if research_delta > 0 or research_before.get("current") != research_after.get("current"):
        evidence.append("RESEARCH_ADVANCED")
    if not evidence:
        evidence.append("NO_CAUSAL_EFFECT_YET")
    examples = []
    for proposal_id, credit in sorted(proposal_credit.items()):
        progress = float(credit["depth_weighted_crafts"]) + float(credit["depth_weighted_material_gain"])
        if progress <= 0:
            continue
        examples.append({
            "proposal_id": proposal_id,
            **credit,
            "reward": min(4.0, progress / seconds),
            "attribution": "PROPOSAL_OWNED_PRODUCT_COUNTER_OR_NET_NEW_COHORT_STOCK",
        })
    owned_crafts_weighted = sum(float(row["depth_weighted_crafts"]) for row in proposal_credit.values())
    owned_progress_weighted = sum(
        float(row["depth_weighted_crafts"]) + float(row["depth_weighted_material_gain"])
        for row in proposal_credit.values()
    )
    residues = []
    stopped_statuses = {
        "no_power": "POWER_INPUT_ABSENT",
        "low_power": "POWER_INPUT_INSUFFICIENT",
        "no_ingredients": "RECIPE_INPUT_ABSENT",
        "item_ingredient_shortage": "RECIPE_INPUT_ABSENT",
        "fluid_ingredient_shortage": "FLUID_INPUT_ABSENT",
        "no_minable_resources": "RESOURCE_INPUT_ABSENT",
    }
    for unit, current in after.get("entities", {}).items():
        previous = (before.get("entities") or {}).get(unit) or {}
        finished_delta = max(0.0, float(current.get("products_finished") or 0.0) - float(previous.get("products_finished") or 0.0))
        if finished_delta > 0:
            continue
        status_name = str(current.get("status_name") or "")
        kind = stopped_statuses.get(status_name)
        missing = []
        if current.get("recipe"):
            held = current.get("inventory_contents") or {}
            missing = [
                row["name"] for row in current.get("recipe_ingredients") or []
                if str(row.get("type") or "item") == "item"
                and float(held.get(str(row.get("name")), 0.0)) < float(row.get("amount") or 0.0)
            ]
            if missing and kind is None:
                kind = "RECIPE_INPUT_NOT_OBSERVED"
        if current.get("source_resource") and status_name not in {"working", "normal"} and kind is None:
            kind = "EXTRACTION_NOT_OBSERVED"
        if kind:
            residues.append({
                "kind": kind,
                "unit_number": int(unit),
                "entity_name": current.get("name"),
                "recipe": current.get("recipe"),
                "missing_inputs": missing,
                "status_name": status_name or None,
                "owner_proposal_id": current.get("owner_proposal_id"),
            })
    tears = spatial_tears(before, after)
    machine_types = {"assembling-machine", "furnace", "mining-drill", "lab"}
    return {
        "schema": "fin-factorio-causal-transition-v0.1",
        "tick_before": before["tick"],
        "tick_after": after["tick"],
        "elapsed_ticks": elapsed_ticks,
        "elapsed_seconds": seconds,
        "generation_before": before.get("generation"),
        "generation_after": after.get("generation"),
        "completed_crafts": completed,
        "depth_weighted_crafts": weighted,
        "crafts_per_second": completed / seconds,
        "depth_weighted_crafts_per_second": weighted / seconds,
        "owned_depth_weighted_crafts_per_second": owned_crafts_weighted / seconds,
        "owned_depth_weighted_progress_per_second": owned_progress_weighted / seconds,
        "proposal_credit": proposal_credit,
        "resource_amount_delta": resource_delta,
        "research_progress_delta": research_delta,
        "belt_item_count_before": belt_before,
        "belt_item_count_after": belt_after,
        "entity_count_after": int(after.get("entity_count") or 0),
        "machine_count_after": sum(1 for row in (after.get("entities") or {}).values() if row.get("type") in machine_types),
        "structure_count_after": int(after.get("structure_count") or 0),
        "predestined_edge_count_after": int(after.get("predestined_edge_count") or 0),
        "carrier_flux_after": float(after.get("carrier_flux") or 0.0),
        "pending_structures_after": int(after.get("pending_structures") or 0),
        "flow_before": float(before.get("flow") or 0.0),
        "flow_after": float(after.get("flow") or 0.0),
        "world_close_decision": (after.get("last_ferment") or {}).get("decision"),
        "evidence": evidence,
        "training_examples": examples,
        "residues": residues,
        "spatial_tears": tears,
        "tear": tears[0] if tears else None,
        "training_law": (
            "proposal-owned completed products and net-new cohort stock receive direct credit; "
            "internal transfers cannot multiply stock; only the connected component around the gained stock returns as action-language ancestry"
        ),
    }


class TemporalCausalMonitor:
    """World-time observer. Every admitted interval becomes evidence, not a label."""

    def __init__(
        self,
        *,
        state_path: Path = STATE_PATH,
        transitions_path: Path = TRANSITIONS_PATH,
        minimum_ticks: int = 120,
    ) -> None:
        self.state_path = state_path
        self.transitions_path = transitions_path
        self.minimum_ticks = minimum_ticks
        self.previous: dict[str, dict[str, Any]] = {}
        if state_path.exists():
            self.previous = json.loads(state_path.read_text(encoding="utf-8")).get("previous") or {}

    def _save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps({
            "schema": "fin-factorio-causal-monitor-state-v0.1",
            "previous": self.previous,
        }, indent=2) + "\n", encoding="utf-8")

    def observe(self, terminal: int, observation: dict[str, Any], catalog: dict[str, Any]) -> dict[str, Any] | None:
        key = str(terminal)
        current = snapshot(observation, catalog)
        previous = self.previous.get(key)
        if previous is None:
            self.previous[key] = current
            self._save()
            return None
        if current["tick"] < int(previous.get("tick") or 0):
            _append(self.transitions_path, {
                "schema": "fin-factorio-causal-timebase-reset-v0.1",
                "terminal_unit": terminal,
                "previous_tick": int(previous.get("tick") or 0),
                "restored_tick": current["tick"],
                "observer_close": "FUTURE_SAMPLE_PULLED_BACK_TO_RESTORED_SAVE",
            })
            self.previous[key] = current
            self._save()
            return None
        if current["tick"] - int(previous.get("tick") or 0) < self.minimum_ticks:
            return None
        transition = compare(previous, current)
        transition["terminal_unit"] = terminal
        _append(self.transitions_path, transition)
        self.previous[key] = current
        self._save()
        return transition
