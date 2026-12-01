from __future__ import annotations

"""Typed Factorio world chart for the resident dual-Qwen array.

This module is an encoder, not a player.  It preserves facts exported by the
Factorio world lane and labels the operands of the stationary Factorio field:

    J^a_ij = kappa^a_ij (phi^a_i - phi^a_j)
    rho^a  = L_kappa phi^a + R^a(phi) - D^a

It never invents geometric proximity, a preferred carrier, a material order,
or a layout.  Recipe dependencies and physical carrier edges are deliberately
kept as different relations.
"""

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from .guard_array import CellProblem, EvidenceRow, WORLD_GAUGE


FIELD_SCHEMA = "fin-factorio-typed-field-v0.1"
CELL_CHART_SCHEMA = "fin-factorio-field-cell-v0.1"
EPSILON = 1e-9
TASK_SCHEMA = "fin-player-assist-task-v0.1"


def validate_assist_task(value: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a caller-bound goal; missing values are not generator guesses."""
    task = json.loads(_canonical(value))
    if task.get("schema") != TASK_SCHEMA or task.get("mode") != "FINISH_AND_IMPROVE_PLAYER_STRUCTURES":
        raise ValueError("unsupported assistance task")
    if not isinstance(task.get("task_id"), str) or not 1 <= len(task["task_id"]) <= 128:
        raise ValueError("task_id must be explicit")
    if task.get("status", "ACTIVE") not in {"ACTIVE", "SUSPENDED", "COMPLETE"}:
        raise ValueError("invalid task status")
    world = task.get("world") or {}
    if not isinstance(world.get("surface"), str) or not world["surface"]:
        raise ValueError("world.surface must be explicit")
    terminal = world.get("terminal_unit")
    if type(terminal) is not int or terminal < 1:
        raise ValueError("world.terminal_unit must be a positive integer")
    for key in ("player_indexes", "target_units"):
        values = task.get(key, [])
        if not isinstance(values, list) or any(type(v) is not int or v < 1 for v in values):
            raise ValueError(f"{key} must contain positive integer identities")
    if not task.get("player_indexes") and not task.get("target_units"):
        raise ValueError("bind player_indexes or target_units")
    completion = task.get("completion") or {}
    if not isinstance(completion.get("output_item"), str) or not completion["output_item"]:
        raise ValueError("completion.output_item must be explicit")
    for key in ("minimum_output_count", "observation_ticks"):
        if type(completion.get(key)) is not int or completion[key] < 1:
            raise ValueError(f"completion.{key} must be a positive integer")
    authority = task.get("authority")
    if not isinstance(authority, dict) or set(authority) != {"build", "configure", "research", "deconstruct"} or any(type(v) is not bool for v in authority.values()):
        raise ValueError("authority must contain explicit boolean permissions")
    if type(task.get("max_actions")) is not int or task["max_actions"] < 1:
        raise ValueError("max_actions must be a positive integer")
    if type(task.get("allow_expansion", False)) is not bool:
        raise ValueError("allow_expansion must be boolean")
    task.setdefault("status", "ACTIVE")
    task.setdefault("allow_expansion", False)
    return task


def player_target_obligations(field: Mapping[str, Any], task: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Locate repairs from actual machine state, retaining ambiguous/idle targets."""
    units, players = set(task.get("target_units") or ()), set(task.get("player_indexes") or ())
    targets = []
    for node in field.get("nodes") or ():
        author = node.get("player_authorship") or {}
        if node.get("unit_number") not in units and author.get("player_index") not in players:
            continue
        if node.get("entity_type") not in {"assembling-machine", "furnace", "mining-drill"}:
            continue
        obligations = []
        idle = node.get("active") is False or node.get("status") in {
            "disabled", "disabled_by_control_behavior", "disabled_by_script",
        }
        if not idle:
            if node.get("entity_type") == "assembling-machine" and not node.get("recipe"):
                obligations.append({"kind": "NEEDS_FUNCTION_BINDING"})
            if node.get("status") in {"no_power", "low_power", "not_connected_to_electric_network"}:
                obligations.append({"kind": "CONNECT_POWER"})
            stock: dict[str, float] = defaultdict(float)
            for row in node.get("inventories") or ():
                stock[str(row.get("name"))] += _number(row.get("amount"))
            for row in node.get("fluids") or ():
                stock[str(row.get("name"))] += _number(row.get("amount"))
            for ingredient in node.get("recipe_ingredients") or ():
                missing = _expected_amount(ingredient) - stock[str(ingredient.get("name"))]
                if missing > EPSILON:
                    obligations.append({"kind": "CONNECT_SUPPLY", "item": ingredient.get("name"), "missing": missing})
            if node.get("status") in {"full_output", "item_production_overload", "fluid_production_overload"}:
                obligations.append({"kind": "CONNECT_OUTPUT"})
        targets.append({
            "unit_number": node["unit_number"], "recipe": node.get("recipe"),
            "position": node.get("position"), "player_authorship": author,
            "binding_authority": "CALLER_EXPLICIT_TARGET" if node["unit_number"] in units else "OBSERVED_PLAYER_EVENT",
            "obligations": obligations, "intentional_idle": idle,
            "products_finished": node.get("products_finished", 0), "status": node.get("status"),
        })
    return sorted(targets, key=lambda row: row["unit_number"])


def assist_proposal_check(cell: CellProblem, proposal: Mapping[str, Any]) -> list[str]:
    """Independent assistance guard, applied after recovery and before dispatch."""
    task = cell.payload.get("task")
    if not task:
        return []
    if task.get("status") != "ACTIVE" or cell.kind != "PLAYER_STRUCTURE_ASSIST":
        return ["task_does_not_authorize_growth"]
    target = cell.payload["target"]
    allowed = {row["kind"] for row in target.get("obligations") or ()} - {"NEEDS_FUNCTION_BINDING"}
    if not allowed:
        return ["target_requires_function_binding_or_world_witness"]
    operation = proposal.get("operation") if proposal.get("kind") == "OPERATION" else proposal.get("blueprint")
    if not isinstance(operation, Mapping):
        return ["assistance_requires_native_bounded_operation"]
    if target["unit_number"] not in (operation.get("assist_target_units") or ()):
        return ["proposal_not_bound_to_selected_player_structure"]
    if operation.get("assist_purpose") not in allowed:
        return ["proposal_purpose_not_an_observed_obligation"]
    cells = list(operation.get("cells") or ())
    for step in operation.get("steps") or ():
        if step.get("kind") == "BLUEPRINT": cells.extend((step.get("blueprint") or {}).get("cells") or ())
    if any(row.get("recipe") == target.get("recipe") and row.get("entity_name", "").startswith("assembling-machine")
           for row in cells):
        return ["duplicate_player_production_line_refused"]
    return []


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _number(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _expected_amount(row: Mapping[str, Any]) -> float:
    if row.get("amount") is not None:
        amount = _number(row.get("amount"))
    elif row.get("amount_min") is not None or row.get("amount_max") is not None:
        amount = 0.5 * (_number(row.get("amount_min")) + _number(row.get("amount_max")))
    else:
        amount = 1.0
    probability = 1.0 if row.get("probability") is None else _number(row.get("probability"), 1.0)
    return amount * probability


def _contents(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for row in rows or ():
        name = row.get("name")
        if name is None:
            continue
        result.append({
            "name": str(name),
            "amount": _number(row.get("count") if row.get("count") is not None else row.get("amount")),
            **({"inventory_index": int(row["inventory_index"])} if row.get("inventory_index") is not None else {}),
        })
    return sorted(result, key=lambda row: (row["name"], row.get("inventory_index", -1)))


def _network_id(entity: Mapping[str, Any], layer: str) -> str | None:
    if layer == "electric":
        value = entity.get("electric_network_id")
    elif layer == "logistic":
        value = (entity.get("logistic_network") or {}).get("network_id")
    elif layer == "rail":
        value = (entity.get("train") or {}).get("id")
    else:
        return None
    return None if value in {None, 0, ""} else str(value)


@dataclass(frozen=True)
class FactorioFieldChart:
    value: Mapping[str, Any]
    sha256: str
    witness_id: str


def world_output_metrics(
    chart: FactorioFieldChart,
    proposal_id: str,
) -> dict[str, Any]:
    """Measure a proposal's exact world-side causal footprint.

    This does not decide what the proposal should have built.  It reads only
    Factorio-authored units, their counters/contents, physical typed edges, and
    the field residue that exists after the action.
    """

    field = chart.value
    owned = []
    for node in field.get("nodes") or ():
        authorship = node.get("authorship") or {}
        if str(authorship.get("proposal_id") or "") == str(proposal_id):
            owned.append(node)
    owned_units = {int(row["unit_number"]) for row in owned}
    stocks: dict[str, float] = defaultdict(float)
    products_finished = 0.0
    working_units: list[int] = []
    for node in owned:
        products_finished += _number(node.get("products_finished"))
        if str(node.get("status") or "").lower() in {"working", "normal"}:
            working_units.append(int(node["unit_number"]))
        for item in node.get("inventories") or ():
            stocks[str(item.get("name") or "unknown")] += _number(item.get("amount"))
        for line in node.get("transport_lines") or ():
            for item in line.get("contents") or ():
                stocks[str(item.get("name") or "unknown")] += _number(item.get("amount"))
        for item in node.get("fluids") or ():
            stocks[str(item.get("name") or "unknown")] += _number(item.get("amount"))
    owned_edges = [
        str(edge.get("edge_id"))
        for edge in field.get("typed_edges") or ()
        if edge.get("from") in owned_units or edge.get("to") in owned_units
    ]
    residual_l1 = sum(
        abs(_number(row.get("rho")))
        for row in field.get("reaction_boundaries") or ()
    )
    return {
        "proposal_id": str(proposal_id),
        "world_witness_id": chart.witness_id,
        "field_sha256": chart.sha256,
        "tick": (field.get("world") or {}).get("tick"),
        "owned_units": sorted(owned_units),
        "owned_entity_count": len(owned),
        "products_finished": products_finished,
        "owned_stocks": dict(sorted(stocks.items())),
        "owned_typed_edge_ids": sorted(owned_edges),
        "working_units": sorted(working_units),
        "reaction_residual_l1": residual_l1,
    }


def compare_world_output_metrics(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
) -> dict[str, Any]:
    """Return the delayed functional consequence without grading a layout."""

    before_stock = {str(k): _number(v) for k, v in (before.get("owned_stocks") or {}).items()}
    after_stock = {str(k): _number(v) for k, v in (after.get("owned_stocks") or {}).items()}
    stock_delta = {
        name: after_stock.get(name, 0.0) - before_stock.get(name, 0.0)
        for name in sorted(set(before_stock) | set(after_stock))
    }
    positive_stock = sum(max(0.0, value) for value in stock_delta.values())
    completed = _number(after.get("products_finished")) - _number(before.get("products_finished"))
    new_edges = sorted(
        set(str(row) for row in after.get("owned_typed_edge_ids") or ())
        - set(str(row) for row in before.get("owned_typed_edge_ids") or ())
    )
    newly_working = sorted(
        set(int(row) for row in after.get("working_units") or ())
        - set(int(row) for row in before.get("working_units") or ())
    )
    elapsed = max(1, int(after.get("tick") or 0) - int(before.get("tick") or 0))
    material_progress = max(0.0, completed) + positive_stock
    causal_relation_progress = len(new_edges) + len(newly_working)
    functional_close = bool(material_progress > EPSILON or causal_relation_progress > 0)
    residual_change = _number(before.get("reaction_residual_l1")) - _number(
        after.get("reaction_residual_l1")
    )
    return {
        "elapsed_ticks": elapsed,
        "products_finished_delta": completed,
        "owned_stock_delta": stock_delta,
        "positive_owned_stock_delta": positive_stock,
        "new_owned_typed_edge_ids": new_edges,
        "newly_working_units": newly_working,
        "reaction_residual_reduction": residual_change,
        "functional_close": functional_close,
        "causal_progress_per_tick": (
            material_progress + float(causal_relation_progress)
        ) / float(elapsed),
    }


def encode_factorio_field(
    observation: Mapping[str, Any],
    catalog: Mapping[str, Any],
    thought: Mapping[str, Any] | None = None,
) -> FactorioFieldChart:
    """Encode exact world facts as a typed reaction/carrier graph.

    The recipe graph says which transformations are lawful.  ``typed_edges``
    says which physical relations Factorio actually reported.  They are never
    collapsed into a generic adjacency edge.
    """

    thought = thought or {}
    authored = {str(key): value for key, value in (observation.get("authored_units") or {}).items()}
    nodes: list[dict[str, Any]] = []
    entity_by_unit: dict[str, Mapping[str, Any]] = {}
    for raw in observation.get("world_entities") or ():
        if raw.get("unit_number") is None:
            continue
        unit = str(raw["unit_number"])
        entity_by_unit[unit] = raw
        nodes.append({
            "node_id": f"entity::{unit}",
            "unit_number": int(raw["unit_number"]),
            "name": raw.get("name"),
            "entity_type": raw.get("type"),
            "position": dict(raw.get("position") or {}),
            "bounding_box": dict(raw.get("bounding_box") or {}),
            "direction": raw.get("direction"),
            "recipe": raw.get("recipe"),
            "recipe_ingredients": [dict(row) for row in raw.get("recipe_ingredients") or ()],
            "recipe_products": [dict(row) for row in raw.get("recipe_products") or ()],
            "source_resource": raw.get("source_resource"),
            "status": raw.get("status_name") or raw.get("status"),
            "crafting_progress": raw.get("crafting_progress"),
            "mining_progress": raw.get("mining_progress"),
            "products_finished": raw.get("products_finished"),
            "energy": raw.get("energy"),
            "inventories": _contents(raw.get("inventories") or ()),
            "transport_lines": [
                {
                    "line_index": row.get("line_index"),
                    "item_count": _number(row.get("item_count")),
                    "contents": _contents(row.get("contents") or ()),
                }
                for row in raw.get("transport_lines") or ()
            ],
            "fluids": _contents(raw.get("fluids") or ()),
            "networks": {
                layer: network
                for layer in ("electric", "logistic", "rail")
                if (network := _network_id(raw, layer)) is not None
            },
            "pickup_position": raw.get("pickup_position"),
            "drop_position": raw.get("drop_position"),
            "authorship": authored.get(unit),
            "player_authorship": (observation.get("player_entities") or {}).get(str(unit), raw.get("player_authorship")),
            "active": raw.get("active"),
            "configuration": raw.get("configuration"),
        })
    nodes.sort(key=lambda row: row["unit_number"])

    typed_edges: list[dict[str, Any]] = []
    for index, edge in enumerate(observation.get("topology_edges") or ()):
        kind = str(edge.get("kind") or "unknown")
        layer = (
            "electric" if kind == "power-network" else
            "material" if kind.startswith("material-") else
            "unknown"
        )
        typed_edges.append({
            "edge_id": str(edge.get("edge_id") or f"world-edge::{index}"),
            "from": edge.get("from"),
            "to": edge.get("to"),
            "layer": layer,
            "relation": kind,
            "authority": "FACTORIO_EXPORTED_RELATION",
        })

    # Network identity is an exact Factorio relation.  Encode a deterministic
    # spanning chain rather than O(n^2) duplicate edges.
    for layer in ("logistic", "rail"):
        groups: dict[str, list[int]] = defaultdict(list)
        for node in nodes:
            network = (node.get("networks") or {}).get(layer)
            if network is not None:
                groups[str(network)].append(int(node["unit_number"]))
        for network, members in sorted(groups.items()):
            members.sort()
            for left, right in zip(members, members[1:]):
                typed_edges.append({
                    "edge_id": f"{layer}::{network}::{left}->{right}",
                    "from": left,
                    "to": right,
                    "layer": layer,
                    "relation": f"shared-{layer}-network",
                    "network_id": network,
                    "authority": "FACTORIO_EXPORTED_NETWORK_ID",
                })
    typed_edges.sort(key=lambda row: str(row["edge_id"]))

    placeables = {
        str(row.get("entity_name")): dict(row)
        for row in catalog.get("placeables") or () if row.get("entity_name")
    }
    recipes = {
        str(row.get("name")): dict(row)
        for row in catalog.get("recipes") or () if row.get("name")
    }
    resources = {
        str(row.get("name")): dict(row)
        for row in catalog.get("resources") or () if row.get("name")
    }
    resource_laws = {
        str(row.get("name")): dict(row)
        for row in catalog.get("resource_laws") or () if row.get("name")
    }

    reaction_boundaries: dict[tuple[str, str], dict[str, Any]] = {}
    for recipe_name, recipe in recipes.items():
        if not recipe.get("enabled"):
            continue
        for product in recipe.get("products") or ():
            item = str(product.get("name") or "")
            if not item:
                continue
            key = (str(product.get("type") or "item"), item)
            boundary = reaction_boundaries.setdefault(key, {
                "substance_type": key[0], "item": item,
                "producer_recipes": [], "consumer_recipes": [],
                "configured_supply_capacity": 0.0,
                "configured_demand_capacity": 0.0,
            })
            boundary["producer_recipes"].append(recipe_name)
        for ingredient in recipe.get("ingredients") or ():
            item = str(ingredient.get("name") or "")
            if not item:
                continue
            key = (str(ingredient.get("type") or "item"), item)
            boundary = reaction_boundaries.setdefault(key, {
                "substance_type": key[0], "item": item,
                "producer_recipes": [], "consumer_recipes": [],
                "configured_supply_capacity": 0.0,
                "configured_demand_capacity": 0.0,
            })
            boundary["consumer_recipes"].append(recipe_name)

    for raw in observation.get("world_entities") or ():
        recipe_name = str(raw.get("recipe") or "")
        recipe = recipes.get(recipe_name)
        if recipe is None:
            continue
        machine = placeables.get(str(raw.get("name") or ""), {})
        crafts = max(EPSILON, _number(machine.get("crafting_speed"), 1.0)) / max(
            EPSILON, _number(recipe.get("energy"), 0.5)
        )
        for product in recipe.get("products") or ():
            key = (str(product.get("type") or "item"), str(product.get("name") or ""))
            if key in reaction_boundaries:
                reaction_boundaries[key]["configured_supply_capacity"] += crafts * _expected_amount(product)
        for ingredient in recipe.get("ingredients") or ():
            key = (str(ingredient.get("type") or "item"), str(ingredient.get("name") or ""))
            if key in reaction_boundaries:
                reaction_boundaries[key]["configured_demand_capacity"] += crafts * _number(ingredient.get("amount"))

    for raw in observation.get("world_entities") or ():
        resource_name = str(raw.get("source_resource") or "")
        if not resource_name:
            continue
        resource = resources.get(resource_name) or resource_laws.get(resource_name) or {}
        machine = placeables.get(str(raw.get("name") or ""), {})
        rate = max(EPSILON, _number(machine.get("mining_speed"), 0.5)) / max(
            EPSILON, _number(resource.get("mining_time"), 1.0)
        )
        products = resource.get("products") or [{"name": resource_name, "type": "item", "amount": 1.0}]
        for product in products:
            key = (str(product.get("type") or "item"), str(product.get("name") or ""))
            boundary = reaction_boundaries.setdefault(key, {
                "substance_type": key[0], "item": key[1],
                "producer_recipes": [], "consumer_recipes": [],
                "configured_supply_capacity": 0.0,
                "configured_demand_capacity": 0.0,
            })
            boundary["configured_supply_capacity"] += rate * _expected_amount(product)

    # A recipe-flow plan may be supplied by an explicit ancestry/replay caller,
    # but the resident array does not require one.  In the live resident path
    # pressure is recovered from the Factorio field itself plus carried array
    # residue; a legacy planner is not allowed to choose the next family first.
    plan = dict(thought.get("recipe_flow_plan") or {})
    for root in plan.get("root_demands") or ():
        key = (str(root.get("type") or "item"), str(root.get("item") or root.get("name") or ""))
        if not key[1]:
            continue
        boundary = reaction_boundaries.setdefault(key, {
            "substance_type": key[0], "item": key[1],
            "producer_recipes": [], "consumer_recipes": [],
            "configured_supply_capacity": 0.0,
            "configured_demand_capacity": 0.0,
        })
        boundary["frontier_demand"] = _number(boundary.get("frontier_demand")) + _number(root.get("rate"))

    boundaries = []
    for key, row in sorted(reaction_boundaries.items()):
        row["producer_recipes"] = sorted(set(row["producer_recipes"]))
        row["consumer_recipes"] = sorted(set(row["consumer_recipes"]))
        row["demand"] = _number(row.get("configured_demand_capacity")) + _number(row.get("frontier_demand"))
        row["rho"] = _number(row.get("configured_supply_capacity")) - row["demand"]
        boundaries.append(row)

    carrier_layers: dict[str, dict[str, Any]] = {}
    for layer in ("material", "fluid", "electric", "logistic", "rail", "circuit"):
        layer_edges = [row for row in typed_edges if row.get("layer") == layer]
        carrier_layers[layer] = {
            "edge_count": len(layer_edges),
            "edge_ids": [row["edge_id"] for row in layer_edges],
            "observed": bool(layer_edges),
        }

    retained_residue = [
        dict(row) if isinstance(row, Mapping) else {"residue": str(row)}
        for row in thought.get("carried_residue") or ()
    ]
    research = dict(catalog.get("research") or {})
    pressure_body = {
        "governing_pressure": str(
            thought.get("governing_pressure") or "THE FACTORY MUST GROW"
        ),
        "intent": thought.get("intent"),
        "recipe_flow_plan": plan,
        "carried_residue": retained_residue,
        "ledger_revision": thought.get("ledger_revision"),
        "world_generation": observation.get("generation"),
        "reaction_residue": [
            {
                "substance_type": row.get("substance_type"),
                "item": row.get("item"),
                "rho": row.get("rho"),
            }
            for row in boundaries
            if abs(_number(row.get("rho"))) > EPSILON
        ],
        "research": research,
        "task": thought.get("task") or observation.get("task"),
    }
    # Revision counters, tick-progress, and other transport metadata must not
    # manufacture a new causal pressure on an unchanged world.  The identity
    # changes only when the cut itself changes: world generation, field
    # residue, carried residue, intent, or the active research relation.
    pressure_identity = {
        "governing_pressure": pressure_body["governing_pressure"],
        "intent": pressure_body["intent"],
        "recipe_flow_plan": pressure_body["recipe_flow_plan"],
        "carried_residue": pressure_body["carried_residue"],
        "world_generation": pressure_body["world_generation"],
        "reaction_residue": pressure_body["reaction_residue"],
        "task": pressure_body["task"],
        "research": {
            key: research.get(key)
            for key in ("current", "enabled")
            if key in research
        },
    }
    pressure_id = (
        thought.get("pressure_id")
        or (thought.get("pressure_receipt") or {}).get("pressure_id")
        or _digest(pressure_identity)
    )

    field: dict[str, Any] = {
        "schema": FIELD_SCHEMA,
        "gauge": WORLD_GAUGE,
        "world": {
            "terminal_unit": observation.get("terminal_unit"),
            "surface": observation.get("surface"),
            "tick": observation.get("tick"),
            "generation": observation.get("generation"),
            "center": dict(observation.get("position") or {}),
            "radius": observation.get("radius"),
            "pending_structures": observation.get("pending_structures"),
        },
        "equations": {
            "transport": "J^a_ij = kappa^a_ij * (phi^a_i - phi^a_j)",
            "residual": "rho^a = L_kappa(phi^a) + R^a(phi) - D^a",
            "stationary_action": "delta S / delta phi^a = rho^a",
            "hessian": "H = delta^2 S / delta phi^2",
        },
        "nodes": nodes,
        "typed_edges": typed_edges,
        "reaction_boundaries": boundaries,
        "carrier_layers": carrier_layers,
        "recipes": [recipes[name] for name in sorted(recipes)],
        "placeables": [placeables[name] for name in sorted(placeables)],
        "resources": [resources[name] for name in sorted(resources)],
        "resource_laws": [resource_laws[name] for name in sorted(resource_laws)],
        "technologies": [dict(row) for row in catalog.get("technologies") or ()],
        "research": dict(catalog.get("research") or {}),
        "reservoir": [dict(row) for row in observation.get("reservoir") or ()],
        "pressure": {
            **pressure_body,
            "pressure_id": pressure_id,
            "source": (
                "EXPLICIT_ANCESTRY_REPLAY"
                if plan else "FACTORIO_FIELD_PLUS_PERSISTENT_ARRAY_RESIDUE"
            ),
        },
        "observer_residue": [dict(row) for row in observation.get("world_entity_export_errors") or ()],
        "authority": {
            "facts": "Factorio",
            "interpretation": "Q_sys || Q_dom faces through deterministic warden",
            "generated_material_increases_rank": False,
        },
    }
    if pressure_body["task"]:
        field["task"] = validate_assist_task(pressure_body["task"])
        field["player_targets"] = player_target_obligations(field, field["task"])
    sha = _digest(field)
    witness = "factorio::{}::{}::{}::{}".format(
        observation.get("terminal_unit"), observation.get("generation"), observation.get("tick"), sha[:16]
    )
    return FactorioFieldChart(field, sha, witness)


def _relevant_nodes(nodes: Sequence[Mapping[str, Any]], item: str | None) -> list[dict[str, Any]]:
    if not item:
        return [dict(row) for row in nodes[:96]]
    related, other = [], []
    for row in nodes:
        names = {
            str(face.get("name"))
            for face in list(row.get("recipe_ingredients") or ()) + list(row.get("recipe_products") or ())
            if face.get("name")
        }
        target = related if item in names or str(row.get("source_resource") or "") == item else other
        target.append(dict(row))
    return (related + other)[:96]


def dependency_cone(field: Mapping[str, Any], target: Mapping[str, Any]) -> dict[str, Any]:
    """Complete closure on exported physical edges and transitive recipe laws.

    Missing/exterior endpoints remain a declared boundary, not invented edges.
    No node/recipe is dropped because it happens to be beyond a count limit.
    """
    nodes = {row["unit_number"]: row for row in field.get("nodes") or ()}
    units = {target["unit_number"]} if target.get("unit_number") in nodes else set()
    items = {str(row["item"]) for row in target.get("obligations") or () if row.get("item")}
    if target.get("item") or target.get("output"):
        items.add(str(target.get("item") or target["output"]))
    recipe_names: set[str] = set()
    changed = True
    while changed:
        before = (len(items), len(recipe_names), len(units))
        for recipe in field.get("recipes") or ():
            if recipe.get("name") == target.get("recipe") or any(row.get("name") in items for row in recipe.get("products") or ()):
                recipe_names.add(recipe["name"])
                items.update(str(row["name"]) for row in recipe.get("ingredients") or ())
        for unit, node in nodes.items():
            if node.get("recipe") in recipe_names or node.get("source_resource") in items or any(
                row.get("name") in items for row in node.get("inventories") or ()
            ):
                units.add(unit)
        for edge in field.get("typed_edges") or ():
            if edge.get("from") in units or edge.get("to") in units:
                units.update(v for v in (edge.get("from"), edge.get("to")) if v in nodes)
        changed = before != (len(items), len(recipe_names), len(units))
    # Generic self-cut has no narrower declared seed: expose its full coverage.
    if not units and not items:
        units = set(nodes)
        recipe_names = {row["name"] for row in field.get("recipes") or ()}
    edges = [dict(row) for row in field.get("typed_edges") or () if row.get("from") in units or row.get("to") in units]
    return {
        "nodes": [dict(nodes[unit]) for unit in sorted(units)], "edges": edges,
        "recipes": [dict(row) for row in field.get("recipes") or () if row["name"] in recipe_names],
        "coverage": {"units": sorted(units), "required_items": sorted(items),
                     "closure": "EXPORTED_PHYSICAL_EDGES_AND_RECIPE_PREDECESSORS",
                     "exterior_endpoints": sorted({v for edge in edges for v in (edge.get("from"), edge.get("to")) if v is not None and v not in nodes}),
                     "observer_residue": field.get("observer_residue") or [], "count_truncation": False},
    }


def _field_payload(
    chart: FactorioFieldChart,
    target: Mapping[str, Any],
    kind: str,
) -> dict[str, Any]:
    field = chart.value
    item = str(target.get("output") or target.get("item") or "") or None
    cone = dependency_cone(field, target)
    local_nodes = cone["nodes"]
    local_units = {row.get("unit_number") for row in local_nodes}
    edges = [
        dict(row) for row in field.get("typed_edges") or ()
        if row.get("from") in local_units or row.get("to") in local_units
    ]
    relevant_recipes = [
        dict(row) for row in field.get("recipes") or ()
        if not item or any(str(face.get("name") or "") == item for face in list(row.get("ingredients") or ()) + list(row.get("products") or ()))
    ]
    relevant_recipes = cone["recipes"]
    boundary = next((
        dict(row) for row in field.get("reaction_boundaries") or ()
        if item and str(row.get("item") or "") == item
    ), {})
    return {
        "schema": CELL_CHART_SCHEMA,
        "field_sha256": chart.sha256,
        "world_witness_id": chart.witness_id,
        "gauge": field.get("gauge"),
        "kind": kind,
        "target": dict(target),
        "task": field.get("task"),
        "field_equations": dict(field.get("equations") or {}),
        "reaction_boundary": boundary,
        "local_nodes": local_nodes,
        "coverage": cone["coverage"],
        "typed_edges": edges,
        "carrier_layers": dict(field.get("carrier_layers") or {}),
        "recipe_laws": relevant_recipes,
        "placeable_prototypes": [dict(row) for row in field.get("placeables") or ()],
        "resources": [dict(row) for row in field.get("resources") or ()],
        "technologies": [dict(row) for row in field.get("technologies") or ()],
        "research": dict(field.get("research") or {}),
        "reservoir": [dict(row) for row in field.get("reservoir") or ()],
        "world": dict(field.get("world") or {}),
        "coordinate_meaning": ["world_supply_capacity", "world_demand_capacity"],
        "action_grammar": [
            "place(entity, position, direction)",
            "configure_recipe(machine, recipe)",
            "connect(carrier_type, source, sink)",
            "set_request_or_filter(interface, item, amount)",
            "set_circuit_condition(interface, expression)",
            "mark_for_deconstruction(proposal_owned_entities)",
        ],
        "forbidden_shortcuts": [
            "geometric_proximity_is_not_connection",
            "recipe_dependency_is_not_a_physical_carrier_edge",
            "no_preferred_layout_or_carrier",
        ],
    }


def decompose_factorio_field(
    chart: FactorioFieldChart,
    *,
    maximum_active_cells: int = 4,
) -> list[CellProblem]:
    """Turn a typed world chart into stable, evidence-bearing array cells."""

    field = chart.value
    pressure = dict(field.get("pressure") or {})
    plan = dict(pressure.get("recipe_flow_plan") or {})
    terminal = str((field.get("world") or {}).get("terminal_unit") or "global")
    pressure_id = str(pressure.get("pressure_id") or f"world::{chart.sha256}")

    targets: list[tuple[str, str, dict[str, Any]]] = []
    for target in field.get("player_targets") or ():
        if any(row["kind"] != "NEEDS_FUNCTION_BINDING" for row in target["obligations"]):
            targets.append((f"player::{target['unit_number']}", "PLAYER_STRUCTURE_ASSIST", target))
    next_family = plan.get("next_family")
    if isinstance(next_family, Mapping):
        family_id = str(next_family.get("family_id") or next_family.get("output") or "next")
        targets.append((f"family::{family_id}", "RECIPE_FAMILY", dict(next_family)))
    for family in plan.get("families") or ():
        if len(targets) >= maximum_active_cells:
            break
        family_id = str(family.get("family_id") or family.get("output") or len(targets))
        suffix = f"family::{family_id}"
        if any(existing[0] == suffix for existing in targets):
            continue
        targets.append((suffix, "RECIPE_FAMILY", dict(family)))
    for residue in plan.get("typed_residues") or ():
        if len(targets) >= maximum_active_cells:
            break
        stable = str(residue.get("residue_id") or residue.get("kind") or len(targets))
        targets.append((f"residue::{stable}", "TYPED_RESIDUE", dict(residue)))

    # Persistent residue is not a new planner.  It is the unclosed product of
    # prior world cuts, returned unchanged as the next pressure.
    for residue in pressure.get("carried_residue") or ():
        if len(targets) >= max(0, maximum_active_cells - 1):
            break
        stable = _digest(residue)[:24]
        targets.append((f"carry::{stable}", "CARRIED_WORLD_RESIDUE", dict(residue)))

    # When no explicit ancestry selected a family, Sort_2 is the field itself:
    # rank the exact recipe-boundary residues by |rho|.  This selects a tear,
    # not a building, carrier, direction, or layout.
    if not plan:
        field_tears = sorted(
            (
                dict(row) for row in field.get("reaction_boundaries") or ()
                if abs(_number(row.get("rho"))) > EPSILON
            ),
            key=lambda row: (
                -abs(_number(row.get("rho"))),
                str(row.get("substance_type") or ""),
                str(row.get("item") or ""),
            ),
        )
        for tear in field_tears:
            if len(targets) >= max(0, maximum_active_cells - 1):
                break
            item = str(tear.get("item") or "unknown")
            suffix = f"field-tear::{tear.get('substance_type') or 'item'}::{item}"
            targets.append((suffix, "REACTION_FIELD_TEAR", tear))

    # The maintained self-cut is always one face of the grid.  It supplies no
    # hand-authored answer: both Qwens see the same exact world and Factorio law
    # and must construct the candidate/counterface themselves.
    self_cut_target = {
        "governing_pressure": pressure.get("governing_pressure") or "THE FACTORY MUST GROW",
        "intent": pressure.get("intent"),
        "field_tear_count": sum(
            1 for row in field.get("reaction_boundaries") or ()
            if abs(_number(row.get("rho"))) > EPSILON
        ),
        "carried_residue_count": len(pressure.get("carried_residue") or ()),
        "world_generation": (field.get("world") or {}).get("generation"),
    }
    if field.get("task"):
        targets = [row for row in targets if row[1] == "PLAYER_STRUCTURE_ASSIST"]
    else:
        if len(targets) >= maximum_active_cells:
            targets = targets[:max(0, maximum_active_cells - 1)]
        targets.append(("maintained-self-cut", "MAINTAINED_SELF_CUT", self_cut_target))

    boundaries = {
        str(row.get("item")): row for row in field.get("reaction_boundaries") or () if row.get("item")
    }
    reservoir = {
        str(row.get("name")): _number(row.get("count"))
        for row in field.get("reservoir") or () if row.get("name")
    }
    cells: list[CellProblem] = []
    for suffix, kind, target in (targets if field.get("task") else targets[:maximum_active_cells]):
        item = str(target.get("output") or target.get("item") or "")
        boundary = boundaries.get(item) or {}
        supply = _number(boundary.get("configured_supply_capacity"))
        demand = _number(target.get("required_output_rate"), _number(boundary.get("demand")))
        if kind == "PLAYER_STRUCTURE_ASSIST":
            supply = _number(target.get("products_finished"))
            demand = float(len(target.get("obligations") or ()))
        elif kind == "TYPED_RESIDUE":
            supply = _number(target.get("available"), reservoir.get(item, 0.0))
            demand = _number(target.get("rate"), 1.0)
        elif kind == "MAINTAINED_SELF_CUT":
            supply = sum(_number(row.get("configured_supply_capacity")) for row in field.get("reaction_boundaries") or ())
            demand = sum(_number(row.get("demand")) for row in field.get("reaction_boundaries") or ())
        # The two independent rows are direct Factorio measurements of the two
        # declared coordinates.  They do not come from either generator.
        evidence = (
            EvidenceRow((1.0, 0.0), supply, chart.witness_id, source="Factorio"),
            EvidenceRow((0.0, 1.0), demand, chart.witness_id, source="Factorio"),
        )
        cells.append(CellProblem(
            cell_id=f"factorio::{terminal}::{suffix}",
            pressure_id=pressure_id,
            kind=kind,
            payload=_field_payload(chart, target, kind),
            model_dimension=2,
            evidence=evidence,
            gauge=WORLD_GAUGE,
            world_discriminable_keys=("seated",),
            dormant=False,
        ))
    return cells
