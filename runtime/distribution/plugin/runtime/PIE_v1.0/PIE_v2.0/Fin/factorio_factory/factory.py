from __future__ import annotations

import hashlib
import heapq
import json
import math
import secrets
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

from factorio_factory.causal import TemporalCausalMonitor
from factorio_factory.curvature_energy import CurvatureMetabolism, HESSIAN_AXES, curvature_energy

import torch
from torch import nn

from .growth import GrowthPlanner
from .recipe_flow import build_recipe_flow_plan, demanded_recipes, vector_with_recipe_flow
from .reasoning import ReasoningBoundary
from .factorio_cortex import EncodedTrajectory, FactorioCortex, typed_factorio_chart
from .recovery import compile_runtime_syndrome


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "factorio_factory_v0_1"
STATE_PATH = RUN_DIR / "observer-state.json"
CURVATURE_PATH = RUN_DIR / "curvature-state.json"
SEED_CHECKPOINT_PATH = RUN_DIR / "factorio-cortex.pt"
CHECKPOINT_PATH = RUN_DIR / "factorio-cortex-live.pt"
CORTEX_TRAJECTORIES_PATH = RUN_DIR / "factorio-cortex-online-trajectories.jsonl"
RECEIPTS_PATH = RUN_DIR / "observer-receipts.jsonl"
ANCESTRY_PATH = RUN_DIR / "blueprint-ancestry.jsonl"
HEALTH_PATH = RUN_DIR / "live-health.json"

CARDINAL = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
SUPPORTED = {"transport-belt", "inserter", "wooden-chest", "small-electric-pole"}
BELT_TYPES = {"transport-belt", "underground-belt", "splitter", "loader", "loader-1x1"}
PIPE_TYPES = {"pipe", "pipe-to-ground", "storage-tank", "pump", "offshore-pump"}
MATERIAL_INTERFACE_TYPES = {
    "assembling-machine", "furnace", "mining-drill", "container",
    "logistic-container", "lab",
}
POWERED_TYPES = {
    "assembling-machine", "mining-drill", "inserter", "lab", "pump",
    "beacon", "roboport", "arithmetic-combinator", "decider-combinator",
    "constant-combinator", "selector-combinator",
}
FEATURE_DIM = 12
EXPERIMENT_OBSERVATION_HORIZON = 3
CORTEX_CANDIDATES_PER_WORLD_ITERATION = 2
def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(canonical(value) + "\n")


def _parent_template(row: dict[str, Any]) -> dict[str, Any] | None:
    if not row.get("seated") or row.get("move_type") != "BIRTH":
        return None
    action = row.get("action") or {}
    cells = action.get("cells") or []
    if len(cells) < 2:
        return None
    first = _xy(cells[0].get("position") or {})
    normalized = []
    for cell in cells:
        position = _xy(cell.get("position") or {})
        normalized.append({
            "entity_name": cell.get("entity_name"),
            "x": position[0] - first[0],
            "y": position[1] - first[1],
            "direction": int(cell.get("direction") or 0),
            **({"recipe": cell["recipe"]} if cell.get("recipe") else {}),
        })
    return {
        "template_id": "low-F-" + str(row.get("candidate_id") or row.get("proposal_id")),
        "source": (
            "RECOVERABLE_CAUSAL_COMPONENT"
            if row.get("metabolic_close") == "SEATED_CAUSAL_COMPONENT"
            else "RECOVERABLE_LOW_F_PARENT"
        ),
        "F_at_seat": float(row.get("F_at_seat") or 0.0),
        "cells": normalized,
    }


def recover_low_curvature_parents(path: Path | None = None, limit: int = 64) -> list[dict[str, Any]]:
    """Recover only birth ancestry that passed both the world and metabolic closes."""
    path = path or ANCESTRY_PATH
    if not path.exists():
        return []
    best: dict[str, dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                template = _parent_template(json.loads(line))
            except (json.JSONDecodeError, TypeError, ValueError):
                continue
            if template:
                best[template["template_id"]] = template
    return sorted(best.values(), key=lambda row: (float(row["F_at_seat"]), row["template_id"]))[:limit]


def _xy(position: dict[str, Any]) -> tuple[float, float]:
    return round(float(position.get("x", 0.0)), 3), round(float(position.get("y", 0.0)), 3)


def _inside(position: tuple[float, float], center: tuple[float, float], radius: float) -> bool:
    # Factorio is a rectilinear tile world. `radius` is retained as the
    # save-compatible setting name, but it is the square's half-extent.
    return max(abs(position[0] - center[0]), abs(position[1] - center[1])) <= radius


def _row_type(row: dict[str, Any], prototype_types: dict[str, str] | None = None) -> str:
    explicit = row.get("type")
    if explicit:
        return str(explicit)
    name = str(row.get("entity_name") or row.get("name") or "")
    inferred = {
        "transport-belt": "transport-belt", "underground-belt": "underground-belt",
        "splitter": "splitter", "inserter": "inserter",
        "long-handed-inserter": "inserter", "fast-inserter": "inserter",
        "burner-inserter": "inserter", "wooden-chest": "container",
        "iron-chest": "container", "steel-chest": "container",
        "small-electric-pole": "electric-pole", "medium-electric-pole": "electric-pole",
        "big-electric-pole": "electric-pole", "pipe": "pipe",
        "pipe-to-ground": "pipe-to-ground", "assembling-machine-1": "assembling-machine",
        "assembling-machine-2": "assembling-machine", "assembling-machine-3": "assembling-machine",
        "stone-furnace": "furnace", "steel-furnace": "furnace",
        "electric-furnace": "furnace", "electric-mining-drill": "mining-drill",
        "burner-mining-drill": "mining-drill", "lab": "lab",
    }
    return str((prototype_types or {}).get(name) or inferred.get(name) or name)


def _row_position(row: dict[str, Any]) -> tuple[float, float]:
    return _xy(row.get("position") or {})


def _row_box(
    row: dict[str, Any], geometry: dict[str, tuple[float, float]] | None = None,
) -> tuple[float, float, float, float]:
    box = row.get("bounding_box") or {}
    if all(key in box for key in ("left", "top", "right", "bottom")):
        return float(box["left"]), float(box["top"]), float(box["right"]), float(box["bottom"])
    x, y = _row_position(row)
    name = str(row.get("entity_name") or row.get("name") or "")
    width, height = (geometry or {}).get(name, (1.0, 1.0))
    return x - width / 2, y - height / 2, x + width / 2, y + height / 2


def _point_reaches(
    row: dict[str, Any], point: tuple[float, float],
    geometry: dict[str, tuple[float, float]] | None = None,
) -> bool:
    left, top, right, bottom = _row_box(row, geometry)
    gap = 0.25
    return left - gap <= point[0] <= right + gap and top - gap <= point[1] <= bottom + gap


def _inserter_points(row: dict[str, Any]) -> tuple[tuple[float, float], tuple[float, float]]:
    position = _row_position(row)
    pickup = row.get("pickup_position")
    drop = row.get("drop_position")
    if pickup and drop:
        return _xy(pickup), _xy(drop)
    dx, dy = CARDINAL.get(int(row.get("direction") or 0), (0, -1))
    # In Factorio the direction points toward pickup; the hand drops on the
    # opposite side.  Exact prototype reach remains the world oracle.
    return (position[0] + dx, position[1] + dy), (position[0] - 1.2 * dx, position[1] - 1.2 * dy)


def _semantic_relation(
    left: dict[str, Any], right: dict[str, Any], *,
    geometry: dict[str, tuple[float, float]] | None = None,
    prototype_types: dict[str, str] | None = None,
) -> str | None:
    """Shadow the Factorio relation laws without treating proximity as an edge."""
    left_type = _row_type(left, prototype_types)
    right_type = _row_type(right, prototype_types)
    left_position, right_position = _row_position(left), _row_position(right)

    for inserter, other in ((left, right), (right, left)):
        if _row_type(inserter, prototype_types) == "inserter":
            pickup, drop = _inserter_points(inserter)
            if _point_reaches(other, pickup, geometry):
                return "material-pickup"
            if _point_reaches(other, drop, geometry):
                return "material-drop"

    for producer, carrier in ((left, right), (right, left)):
        if _row_type(producer, prototype_types) == "mining-drill" and _row_type(carrier, prototype_types) in BELT_TYPES:
            dx, dy = CARDINAL.get(int(producer.get("direction") or 0), (0, -1))
            left_box, top_box, right_box, bottom_box = _row_box(producer, geometry)
            half_extent = 0.5 * ((right_box - left_box) if dx else (bottom_box - top_box))
            producer_position = _row_position(producer)
            output = (
                producer_position[0] + dx * (half_extent + 0.5),
                producer_position[1] + dy * (half_extent + 0.5),
            )
            carrier_position = _row_position(carrier)
            if abs(output[0] - carrier_position[0]) <= 0.25 and abs(output[1] - carrier_position[1]) <= 0.25:
                return "material-extraction-output"

    for belt, other in ((left, right), (right, left)):
        if _row_type(belt, prototype_types) in BELT_TYPES and _row_type(other, prototype_types) in BELT_TYPES:
            dx, dy = CARDINAL.get(int(belt.get("direction") or 0), (0, -1))
            belt_position = left_position if belt is left else right_position
            output = (belt_position[0] + dx, belt_position[1] + dy)
            if abs(output[0] - _row_position(other)[0]) <= 0.25 and abs(output[1] - _row_position(other)[1]) <= 0.25:
                return "material-belt"

    if left_type in PIPE_TYPES and right_type in PIPE_TYPES:
        if abs(left_position[0] - right_position[0]) + abs(left_position[1] - right_position[1]) <= 1.01:
            return "fluid-network"

    if left_type == "electric-pole" or right_type == "electric-pole":
        pole, other = (left, right) if left_type == "electric-pole" else (right, left)
        pole_position, other_position = _row_position(pole), _row_position(other)
        distance = math.dist(pole_position, other_position)
        other_type = _row_type(other, prototype_types)
        if other_type == "electric-pole" and distance <= 7.5:
            return "power-wire"
        if other_type in POWERED_TYPES and distance <= 3.5:
            return "power-supply"
    return None


def sort_world(observation: dict[str, Any]) -> dict[str, Any]:
    """Sort_2: convert the Factorio readout into stable entities and exposed ports."""
    entities = sorted(
        observation.get("world_entities") or [],
        key=lambda row: (str(row.get("name")), int(row.get("unit_number") or 0)),
    )
    occupied = {_xy(row.get("position") or {}) for row in entities}
    center = _xy(observation.get("position") or {})
    radius = float(observation.get("radius") or 1.0)
    infrastructure_boxes: list[dict[str, float]] = []
    if observation.get("terminal_unit") is not None:
        # The aperture is excluded from the factory ecology, correctly, but it
        # still occupies a real Factorio tile.  Preserve its physical boundary
        # in the projection chart without promoting it to a factory node.
        infrastructure_boxes.append({
            "left": center[0] - 0.5, "top": center[1] - 0.5,
            "right": center[0] + 0.5, "bottom": center[1] + 0.5,
        })
    ports: list[dict[str, Any]] = []
    def carried_items(entity: dict[str, Any]) -> list[str]:
        names = {
            str(row.get("name")) for row in entity.get("inventories") or [] if row.get("name")
        }
        for line in entity.get("transport_lines") or []:
            names.update(str(row.get("name")) for row in line.get("contents") or [] if row.get("name"))
        return sorted(names)
    def clear(position: tuple[float, float]) -> bool:
        if position in occupied or not _inside(position, center, radius):
            return False
        half = 0.4
        return not any(
            position[0] - half < float((row.get("bounding_box") or {}).get("right", -1e9))
            and position[0] + half > float((row.get("bounding_box") or {}).get("left", 1e9))
            and position[1] - half < float((row.get("bounding_box") or {}).get("bottom", -1e9))
            and position[1] + half > float((row.get("bounding_box") or {}).get("top", 1e9))
            for row in entities if row.get("bounding_box")
        )
    # Recover material-component typing from declared causal roles, not belt
    # occupancy. An empty belt downstream of an iron miner is still an
    # iron-ore carrier; otherwise a quiescent lawful line becomes invisible.
    parent = list(range(len(entities)))
    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index
    def union(left: int, right: int) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root
    for left in range(len(entities)):
        for right in range(left + 1, len(entities)):
            relation = _semantic_relation(entities[left], entities[right])
            if relation and relation.startswith("material-"):
                union(left, right)
    component_items: dict[int, set[str]] = {}
    for index, entity in enumerate(entities):
        names = set(carried_items(entity))
        if entity.get("source_resource"):
            names.add(str(entity["source_resource"]))
        names.update(
            str(row.get("name")) for row in entity.get("recipe_products") or [] if row.get("name")
        )
        component_items.setdefault(find(index), set()).update(names)
    declared_by_unit = {
        int(entity.get("unit_number") or -(index + 1)): sorted(component_items.get(find(index), set()))
        for index, entity in enumerate(entities)
    }
    for entity in entities:
        position = _xy(entity.get("position") or {})
        box = entity.get("bounding_box") or {}
        direction = int(entity.get("direction") or 0)
        entity_type = str(entity.get("type") or "")
        port_specs: list[tuple[str, int, float]] = []
        if entity_type in BELT_TYPES:
            port_specs.append(("material-belt-output", direction, 1.0))
        if entity_type in MATERIAL_INTERFACE_TYPES:
            for port_direction in CARDINAL:
                dx, dy = CARDINAL[port_direction]
                half_extent = (
                    max(abs(float(box.get("left", position[0])) - position[0]), abs(float(box.get("right", position[0])) - position[0]))
                    if dx else
                    max(abs(float(box.get("top", position[1])) - position[1]), abs(float(box.get("bottom", position[1])) - position[1]))
                )
                port_specs.append(("material-interface", port_direction, max(1.0, math.ceil((half_extent + 0.5) * 2) / 2)))
        if entity_type == "electric-pole":
            for port_direction in CARDINAL:
                port_specs.append(("power-extension", port_direction, 6.0))
        for kind, port_direction, distance in port_specs:
            dx, dy = CARDINAL.get(port_direction, (0, -1))
            target = (position[0] + dx * distance, position[1] + dy * distance)
            if clear(target):
                ports.append({
                    "owner_unit": entity.get("unit_number"),
                    "owner_name": entity.get("name"),
                    "owner_type": entity.get("type"),
                    "owner_position": entity.get("position"),
                    "kind": kind,
                    "position": {"x": target[0], "y": target[1]},
                    "direction": port_direction,
                    "carried_items": carried_items(entity),
                    "declared_items": declared_by_unit.get(int(entity.get("unit_number") or 0), []),
                })
    ports.sort(key=lambda row: (row["position"]["x"], row["position"]["y"], row["direction"]))
    ledger = {
        "entity_count": len(entities),
        "entities": entities,
        "occupied": [list(row) for row in sorted(occupied)],
        "blocked_boxes": (
            [row["bounding_box"] for row in entities if row.get("bounding_box")]
            + infrastructure_boxes
        ),
        "open_ports": ports,
        "center": {"x": center[0], "y": center[1]},
        "radius": radius,
    }
    # Projection collisions are facts about the occupied geometry, not about
    # transient inventories, belt contents, machine progress, or power state.
    # Keep that quotient separately so a world-refuted coordinate does not
    # become falsely novel every time material moves through the same factory.
    ledger["geometry_fingerprint"] = digest({
        "center": ledger["center"],
        "radius": ledger["radius"],
        "entities": [{
            "unit_number": row.get("unit_number"),
            "name": row.get("name"),
            "position": row.get("position"),
            "direction": row.get("direction"),
            "bounding_box": row.get("bounding_box"),
        } for row in entities],
        "infrastructure_boxes": infrastructure_boxes,
    })
    ledger["fingerprint"] = digest(ledger)
    return ledger


def _line_cells(anchor: tuple[float, float], direction: int, length: int = 5) -> list[dict[str, Any]]:
    dx, dy = CARDINAL[direction]
    return [
        {"entity_name": "transport-belt", "position": {"x": anchor[0] + dx * step, "y": anchor[1] + dy * step}, "direction": direction}
        for step in range(length)
    ]


def _transfer_cells(anchor: tuple[float, float], direction: int) -> list[dict[str, Any]]:
    dx, dy = CARDINAL[direction]
    return [
        {"entity_name": "wooden-chest", "position": {"x": anchor[0], "y": anchor[1]}, "direction": 0},
        {"entity_name": "inserter", "position": {"x": anchor[0] + dx, "y": anchor[1] + dy}, "direction": direction},
        {"entity_name": "transport-belt", "position": {"x": anchor[0] + 2 * dx, "y": anchor[1] + 2 * dy}, "direction": direction},
        {"entity_name": "transport-belt", "position": {"x": anchor[0] + 3 * dx, "y": anchor[1] + 3 * dy}, "direction": direction},
    ]


def audit_blueprint(
    blueprint: dict[str, Any],
    ledger: dict[str, Any],
    supported: set[str] | None = None,
    geometry: dict[str, tuple[float, float]] | None = None,
    prototype_types: dict[str, str] | None = None,
) -> dict[str, Any]:
    cells = blueprint.get("cells") or []
    positions = [_xy(cell.get("position") or {}) for cell in cells]
    occupied = {tuple(row) for row in ledger.get("occupied") or []}
    center = _xy(ledger.get("center") or {})
    radius = float(ledger.get("radius") or 1.0)
    candidate_rows = [{**cell, "position": cell.get("position") or {}} for cell in cells]
    world_rows = ledger.get("entities") or []

    connected = True
    remaining = set(range(len(cells)))
    if remaining:
        frontier = [remaining.pop()]
        while frontier:
            left = frontier.pop()
            for right in list(remaining):
                if _semantic_relation(
                    candidate_rows[left], candidate_rows[right],
                    geometry=geometry, prototype_types=prototype_types,
                ):
                    remaining.remove(right)
                    frontier.append(right)
        connected = not remaining
    attaches = not world_rows or any(
        _semantic_relation(cell, world, geometry=geometry, prototype_types=prototype_types)
        for cell in candidate_rows for world in world_rows
    )
    flow_family = blueprint.get("recipe_flow_family") or {}
    expected_machine = str(flow_family.get("machine") or "")
    expected_recipe = str(flow_family.get("recipe") or "")
    expected_output = str(flow_family.get("output") or "")
    family_claimed = bool(flow_family)
    machine_cells = [
        cell for cell in cells
        if not expected_machine or str(cell.get("entity_name") or "") == expected_machine
    ]
    machine_type = _row_type(
        {"entity_name": expected_machine}, prototype_types,
    ) if expected_machine else ""
    # Factorio has two distinct kinds of recipe realization. Assemblers carry
    # an explicit configured recipe. Furnaces acquire a recipe from the item
    # that reaches them, while drills acquire their product from the resource
    # under their footprint. A plan must therefore contain its claimed
    # operator in every case, but only configurable operators can be required
    # to carry a literal recipe field before the world runs it.
    if not family_claimed:
        family_realized = True
    elif not machine_cells:
        family_realized = False
    elif machine_type == "mining-drill":
        family_realized = bool(expected_output) and any(
            str(cell.get("source_resource") or "") == expected_output
            for cell in machine_cells
        )
    elif expected_recipe and machine_type in {"assembling-machine", "rocket-silo"}:
        family_realized = any(
            str(cell.get("recipe") or "") == expected_recipe for cell in machine_cells
        )
    elif expected_recipe and not machine_type:
        family_realized = any(
            str(cell.get("recipe") or "") == expected_recipe for cell in machine_cells
        )
    else:
        family_realized = True
    projection_guards = {
        "multi_entity": 2 <= len(cells) <= 64,
        "supported_entities": all(cell.get("entity_name") in (supported or SUPPORTED) for cell in cells),
        "unique_cells": len(positions) == len(set(positions)),
        "inside_aperture": all(_inside(position, center, radius) for position in positions),
        "no_known_overlap": all(
            position not in occupied and not any(
                _row_box(candidate_rows[index], geometry)[0] < float(box["right"])
                and _row_box(candidate_rows[index], geometry)[2] > float(box["left"])
                and _row_box(candidate_rows[index], geometry)[1] < float(box["bottom"])
                and _row_box(candidate_rows[index], geometry)[3] > float(box["top"])
                for box in ledger.get("blocked_boxes") or []
            )
            for index, position in enumerate(positions)
        ),
    }
    # These are observable hypotheses, not projection laws.  Requiring them
    # before a candidate enters Factorio demands that the proposer already
    # know the useful move and prevents genuine failure from ever being built.
    # Carry their falsity through several material cohorts; later world
    # consequence may reinforce, revise, or explicitly deconstruct the work.
    semantic_observations = {
        "candidate_connected": connected,
        "attaches_or_nucleates": attaches,
        "causal_recipe_member": family_realized,
    }
    guards = {**projection_guards, **semantic_observations}
    return {
        "admitted": all(projection_guards.values()),
        "guards": guards,
        "projection_guards": projection_guards,
        "experimental_residue": [
            f"rho_experiment::{name}" for name, value in semantic_observations.items() if not value
        ],
    }


def _features(candidate: dict[str, Any], observation: dict[str, Any], ledger: dict[str, Any]) -> list[float]:
    cells = candidate["blueprint"]["cells"]
    kinds = {cell["entity_name"] for cell in cells}
    audit = candidate["audit"]
    return [
        min(1.0, len(cells) / 16.0),
        1.0 if "transport-belt" in kinds else 0.0,
        1.0 if "inserter" in kinds else 0.0,
        1.0 if "wooden-chest" in kinds else 0.0,
        1.0 if candidate.get("attachment_port") else 0.0,
        sum(1.0 for value in audit["guards"].values() if value) / len(audit["guards"]),
        min(1.0, float(observation.get("entity_count") or 0) / 128.0),
        min(1.0, len(observation.get("structures") or []) / 32.0),
        min(1.0, float(observation.get("predestined_edge_count") or 0) / 128.0),
        min(1.0, float(observation.get("carrier_flux") or 0) / 20.0),
        min(1.0, len(ledger.get("open_ports") or []) / 64.0),
        min(1.0, float(observation.get("generation") or 0) / 1000.0),
    ]


def _direction(left: tuple[float, float], right: tuple[float, float]) -> int:
    dx, dy = right[0] - left[0], right[1] - left[1]
    if abs(dx) >= abs(dy):
        return 4 if dx > 0 else 12
    return 8 if dy > 0 else 0


def _bridge_cells(
    start: tuple[float, float],
    finish: tuple[float, float],
    *,
    occupied: set[tuple[float, float]] | None = None,
    blocked_boxes: list[dict[str, float]] | None = None,
    center: tuple[float, float] = (0.0, 0.0),
    radius: float = 128.0,
    start_port: dict[str, Any] | None = None,
    finish_port: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Find a bounded empty route; endpoint types express actual transfer."""
    start_semantic = (start_port or {}).get("kind") == "material-interface"
    finish_semantic = (finish_port or {}).get("kind") == "material-interface"
    start_vector = CARDINAL.get(int((start_port or {}).get("direction") or 0), (0, -1))
    finish_vector = CARDINAL.get(int((finish_port or {}).get("direction") or 0), (0, -1))
    route_start = (
        (round(start[0] + start_vector[0], 3), round(start[1] + start_vector[1], 3))
        if start_semantic else start
    )
    route_finish = (
        (round(finish[0] + finish_vector[0], 3), round(finish[1] + finish_vector[1], 3))
        if finish_semantic else finish
    )
    blocked = set(occupied or set()) - {start, finish}
    def geometrically_blocked(position: tuple[float, float]) -> bool:
        if position in {start, finish}:
            return False
        half = 0.4
        return any(
            position[0] - half < float(box["right"])
            and position[0] + half > float(box["left"])
            and position[1] - half < float(box["bottom"])
            and position[1] + half > float(box["top"])
            for box in blocked_boxes or []
        )
    if route_start in blocked or route_finish in blocked or geometrically_blocked(route_start) or geometrically_blocked(route_finish):
        return []
    frontier: list[tuple[float, int, tuple[float, float]]] = [(0.0, 0, route_start)]
    previous: dict[tuple[float, float], tuple[float, float] | None] = {route_start: None}
    serial = 0
    while frontier:
        _, _, current = heapq.heappop(frontier)
        if current == route_finish:
            break
        if len(previous) > 8192:
            return []
        for dx, dy in CARDINAL.values():
            neighbor = (round(current[0] + dx, 3), round(current[1] + dy, 3))
            if neighbor in previous or neighbor in blocked or geometrically_blocked(neighbor) or not _inside(neighbor, center, radius):
                continue
            previous[neighbor] = current
            serial += 1
            cost = abs(neighbor[0] - route_start[0]) + abs(neighbor[1] - route_start[1])
            heuristic = abs(neighbor[0] - route_finish[0]) + abs(neighbor[1] - route_finish[1])
            heapq.heappush(frontier, (cost + heuristic, serial, neighbor))
    if route_finish not in previous:
        return []
    route, cursor = [], route_finish
    while cursor is not None:
        route.append(cursor)
        cursor = previous[cursor]
    route.reverse()
    if start_semantic:
        route.insert(0, start)
    if finish_semantic:
        route.append(finish)
    if not 2 <= len(route) <= 64:
        return []
    cells: list[dict[str, Any]] = []
    for index, position in enumerate(route):
        next_position = route[index + 1] if index + 1 < len(route) else position
        direction = _direction(position, next_position) if next_position != position else (
            int((finish_port or {}).get("direction") or 0)
        )
        entity_name = "transport-belt"
        if index == 0 and start_semantic:
            entity_name = "inserter"
            direction = int((start_port or {}).get("direction") or direction)
        if index == len(route) - 1 and finish_semantic:
            entity_name = "inserter"
            direction = (int((finish_port or {}).get("direction") or 0) + 8) % 16
        cells.append({"entity_name": entity_name, "position": {"x": position[0], "y": position[1]}, "direction": direction})
    return cells


def _bridge_blueprints(observation: dict[str, Any], ledger: dict[str, Any]) -> list[dict[str, Any]]:
    structures = observation.get("structures") or []
    if len(structures) < 2:
        return []
    unit_to_structure = {
        int(unit): str(row.get("structure_id"))
        for row in structures for unit in row.get("member_units") or []
    }
    by_structure: dict[str, list[dict[str, Any]]] = {}
    for port in ledger.get("open_ports") or []:
        if port.get("kind") not in {"material-belt-output", "material-interface"}:
            continue
        owner = port.get("owner_unit")
        structure = unit_to_structure.get(int(owner)) if owner is not None else None
        if structure:
            by_structure.setdefault(structure, []).append(port)
    ids = sorted(by_structure)[:16]
    pairs: list[tuple[float, dict[str, Any], dict[str, Any], str, str]] = []
    for left_index, left_id in enumerate(ids):
        for right_id in ids[left_index + 1:]:
            for left in by_structure[left_id][:12]:
                for right in by_structure[right_id][:12]:
                    a, b = _xy(left["position"]), _xy(right["position"])
                    distance = abs(a[0] - b[0]) + abs(a[1] - b[1])
                    pairs.append((distance, left, right, left_id, right_id))
    pairs.sort(key=lambda row: (row[0], row[3], row[4]))
    result = []
    for _, left, right, left_id, right_id in pairs[:12]:
        cells = _bridge_cells(
            _xy(left["position"]), _xy(right["position"]),
            occupied={tuple(row) for row in ledger.get("occupied") or []},
            blocked_boxes=ledger.get("blocked_boxes") or [],
            center=_xy(ledger.get("center") or {}),
            radius=float(ledger.get("radius") or 1),
            start_port=left,
            finish_port=right,
        )
        if 2 <= len(cells) <= 64:
            result.append({
                "name": f"bridge-{left_id}-{right_id}", "cells": cells,
                "intent": "CONNECT_COMPONENTS", "attachment_port": left,
            })
    return result


def _translated_demonstrations(
    templates: list[dict[str, Any]], sources: list[dict[str, Any]],
    flow_family: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    result = []
    for template in templates[:32]:
        template_cells = list(template.get("cells") or [])
        if not template_cells:
            continue
        max_x = max(float(cell.get("x") or 0) for cell in template_cells)
        max_y = max(float(cell.get("y") or 0) for cell in template_cells)
        for source in sources[:8]:
            anchor = _xy(source["position"])
            dx, dy = CARDINAL.get(int(source.get("direction") or 4), (1, 0))
            # Recovered examples are normalized at their minimum corner. Put
            # that rectangle beyond the port; the old translation put its
            # origin on the existing entity and failed the overlap audit.
            origin_x = anchor[0] + 2 if dx >= 0 else anchor[0] - max_x - 2
            origin_y = anchor[1] + 2 if dy >= 0 else anchor[1] - max_y - 2
            cells = [{
                "entity_name": cell["entity_name"],
                "position": {
                    "x": origin_x + float(cell.get("x") or 0),
                    "y": origin_y + float(cell.get("y") or 0),
                },
                "direction": int(cell.get("direction") or 0),
                **({"recipe": cell["recipe"]} if cell.get("recipe") else {}),
            } for cell in template_cells]
            result.append({
                "name": f"copy-{template['template_id']}", "cells": cells,
                "intent": "COPY_PLAYER_ANCESTRY", "attachment_port": source,
                "recipe_flow_family": flow_family,
            })
    return result


def _relevant_demonstrations(
    templates: list[dict[str, Any]], thought: dict[str, Any],
) -> list[dict[str, Any]]:
    """Recover examples containing the machine or recipe demanded by R(t)."""
    machine = str(thought.get("selected_machine") or "")
    family = (thought.get("recipe_flow_plan") or {}).get("next_family") or {}
    recipe = str(family.get("recipe") or (thought.get("production_goal") or {}).get("name") or "")
    relevant = []
    for template in templates:
        cells = template.get("cells") or []
        if machine and any(str(cell.get("entity_name") or "") == machine for cell in cells):
            relevant.append(template)
        elif recipe and any(str(cell.get("recipe") or "") == recipe for cell in cells):
            relevant.append(template)
    return relevant[:32]


def _machine_blueprints(
    thought: dict[str, Any], sources: list[dict[str, Any]], ledger: dict[str, Any],
) -> list[dict[str, Any]]:
    machine = thought.get("selected_machine")
    if not machine:
        return []
    law = thought.get("factorio_law") or {}
    face = next((row for row in law.get("placeables") or [] if row.get("entity_name") == machine), None)
    if not face:
        return []
    result: list[dict[str, Any]] = []
    flow_family = thought.get("recipe_flow_plan", {}).get("next_family") or {}
    if face.get("entity_type") == "mining-drill":
        target_resource = str(flow_family.get("resource_name") or flow_family.get("output") or "")
        for resource in law.get("resources") or []:
            if target_resource and str(resource.get("name") or "") != target_resource:
                continue
            for sample in (resource.get("samples") or [])[:4]:
                sx, sy = _xy(sample)
                width = int(face.get("tile_width") or 1)
                center = (round(sx) if width % 2 == 0 else math.floor(sx) + 0.5,
                          round(sy) if width % 2 == 0 else math.floor(sy) + 0.5)
                cells = [{
                    "entity_name": machine,
                    "position": {"x": center[0], "y": center[1]},
                    "direction": 4,
                    # This is not a decorative family label: the sampled
                    # resource cell is the drill's actual Factorio operand.
                    "source_resource": str(resource.get("name") or ""),
                }]
                cells.extend(_line_cells((center[0] + width / 2 + 0.5, center[1]), 4, 4))
                result.append({
                    "name": f"extract-{resource.get('name')}", "cells": cells,
                    "intent": "ESTABLISH_EXTRACTION", "recipe_flow_family": flow_family or None,
                })
        return result

    recipe = None
    categories = set(face.get("crafting_categories") or [])
    if face.get("entity_type") == "assembling-machine":
        goal = thought.get("production_goal") or {}
        if goal.get("enabled") and goal.get("category") in categories:
            recipe = goal.get("name")
        if not recipe:
            recipe = next((row.get("name") for row in law.get("recipes") or []
                           if row.get("enabled") and row.get("category") in categories
                           and "recycling" not in str(row.get("category"))), None)
    available = thought.get("available_inventory") or {}
    if int(available.get("inserter") or 0) < 1:
        return []
    material_sources = [
        source for source in sources
        if source.get("kind") in {"material-belt-output", "material-interface"}
    ][:64]
    required_inputs = {
        str(row.get("name")) for row in (flow_family.get("ingredients") or (thought.get("production_goal") or {}).get("ingredients") or [])
        if row.get("name") and str(row.get("type") or "item") == "item"
    }
    matching_sources = [
        source for source in material_sources
        if required_inputs.intersection(
            set(source.get("carried_items") or []) | set(source.get("declared_items") or [])
        )
    ]
    matching_sources.sort(key=lambda source: (
        source.get("kind") != "material-belt-output",
        float((source.get("position") or {}).get("x") or 0.0),
        float((source.get("position") or {}).get("y") or 0.0),
    ))
    if required_inputs:
        material_sources = matching_sources
    for source in material_sources:
        # A producer does not attach because its collision box touches the old
        # factory.  It attaches through a concrete transfer relation: the new
        # inserter picks from an existing belt and drops into the recipe
        # machine.  Factorio remains the exact reach/collision oracle.
        anchor = _xy(source["position"])
        direction = int(source.get("direction") or 4)
        dx, dy = CARDINAL.get(direction, (1, 0))
        width = float(face.get("tile_width") or 1)
        machine_distance = (width + 1.0) / 2.0
        for lateral in (0,):
            px, py = -dy * lateral, dx * lateral
            inserter_position = (anchor[0] + px, anchor[1] + py)
            cells = [{
                "entity_name": "inserter",
                "position": {"x": inserter_position[0], "y": inserter_position[1]},
                "direction": (direction + 8) % 16,
            }, {
                "entity_name": machine,
                "position": {
                    "x": inserter_position[0] + machine_distance * dx,
                    "y": inserter_position[1] + machine_distance * dy,
                },
                "direction": direction,
                **({"recipe": recipe} if recipe else {}),
            }]
            if int(available.get("inserter") or 0) >= 2 and int(available.get("wooden-chest") or 0) >= 1:
                # Give the recipe cell an explicit product boundary.  The
                # second inserter extracts from the machine into a chest; it is
                # a material relation, not decorative physical adjacency.
                out_dx, out_dy = -dy, dx
                output_inserter = (
                    inserter_position[0] + machine_distance * dx + 2.0 * out_dx,
                    inserter_position[1] + machine_distance * dy + 2.0 * out_dy,
                )
                cells.extend([{
                    "entity_name": "inserter",
                    "position": {"x": output_inserter[0], "y": output_inserter[1]},
                    "direction": (_direction((0.0, 0.0), (-out_dx, -out_dy))) % 16,
                }, {
                    "entity_name": "wooden-chest",
                    "position": {
                        "x": output_inserter[0] + out_dx,
                        "y": output_inserter[1] + out_dy,
                    },
                    "direction": 0,
                }])
            result.append({
                "name": f"recipe-cell-{machine}-{recipe or 'unassigned'}-{lateral}", "cells": cells,
                "intent": thought.get("intent") or "INTRODUCE_PRODUCTION_CAPABILITY",
                "attachment_port": source, "recipe_flow_family": flow_family or None,
            })
    return result


def _repair_blueprints(thought: dict[str, Any], ledger: dict[str, Any]) -> list[dict[str, Any]]:
    repair = thought.get("repair_target") or {}
    target_unit = repair.get("unit_number")
    required_item = thought.get("required_item")
    if target_unit is None or not required_item:
        return []
    sources = [
        port for port in ledger.get("open_ports") or []
        if port.get("owner_unit") != target_unit
        and port.get("kind") in {"material-belt-output", "material-interface"}
        and required_item in (port.get("carried_items") or [])
    ]
    sinks = [
        port for port in ledger.get("open_ports") or []
        if port.get("owner_unit") == target_unit and port.get("kind") == "material-interface"
    ]
    result = []
    for source in sources[:16]:
        for sink in sinks[:4]:
            cells = _bridge_cells(
                _xy(source["position"]), _xy(sink["position"]),
                occupied={tuple(row) for row in ledger.get("occupied") or []},
                blocked_boxes=ledger.get("blocked_boxes") or [],
                center=_xy(ledger.get("center") or {}),
                radius=float(ledger.get("radius") or 1),
                start_port=source, finish_port=sink,
            )
            if 2 <= len(cells) <= 64:
                result.append({
                    "name": f"supply-{required_item}-to-{target_unit}",
                    "cells": cells,
                    "intent": "SUPPLY_RECIPE_INPUT",
                    "attachment_port": source,
                })
    return result


def generate_blueprints(
    observation: dict[str, Any], ledger: dict[str, Any], *,
    demonstrations: list[dict[str, Any]] | None = None,
    thought: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate_2: candidate DAGs are generated here, never inside Factorio."""
    center = _xy(ledger["center"])
    # Filtering belongs to the generator for the current intent.  Truncating
    # the globally sorted port ledger here made a large factory hide every
    # belt-output port behind unrelated machine/power ports.
    sources = list(ledger.get("open_ports") or [])[:256]
    if not sources:
        sources = [
            {"position": {"x": center[0] + dx * 3, "y": center[1] + dy * 3}, "direction": direction}
            for direction, (dx, dy) in CARDINAL.items()
        ]
    supported = set(SUPPORTED)
    geometry: dict[str, tuple[float, float]] = {name: (1.0, 1.0) for name in SUPPORTED}
    prototype_types: dict[str, str] = {}
    for row in ((thought or {}).get("factorio_law") or {}).get("placeables") or []:
        if row.get("entity_name"):
            name = str(row["entity_name"])
            supported.add(name)
            geometry[name] = (float(row.get("tile_width") or 1), float(row.get("tile_height") or 1))
            if row.get("entity_type"):
                prototype_types[name] = str(row["entity_type"])
    raw_blueprints: list[dict[str, Any]] = []
    intent = (thought or {}).get("intent")
    bridges = _bridge_blueprints(observation, ledger)
    if intent == "CARRY_UNMEETABLE_DEMAND":
        raw_blueprints = []
    elif intent == "CONNECT_COMPONENTS":
        raw_blueprints.extend(bridges)
    elif intent == "SUPPLY_RECIPE_INPUT":
        raw_blueprints.extend(_repair_blueprints(thought or {}, ledger))
    elif intent in {"INTRODUCE_PRODUCTION_CAPABILITY", "ESTABLISH_MATERIAL_PRODUCTION", "ESTABLISH_UPSTREAM_PRODUCTION", "ESTABLISH_EXTRACTION"}:
        # Selection must remain faithful to the pressure that generated the
        # surface. A belt stub is not a candidate answer to "manufacture
        # belts", even if it is geometrically and materially affordable.
        raw_blueprints.extend(_machine_blueprints(thought or {}, sources, ledger))
        relevant = _relevant_demonstrations(demonstrations or [], thought or {})
        raw_blueprints.extend(_translated_demonstrations(
            relevant, sources, (thought or {}).get("recipe_flow_plan", {}).get("next_family") or None,
        ))
    elif intent == "COPY_AND_VARY_PLAYER_ANCESTRY":
        raw_blueprints.extend(_translated_demonstrations(demonstrations or [], sources))
    else:
        raw_blueprints.extend(_machine_blueprints(thought or {}, sources, ledger))
        raw_blueprints.extend(_translated_demonstrations(demonstrations or [], sources))
        for source in sources:
            anchor = _xy(source["position"])
            direction = int(source.get("direction") or 0)
            raw_blueprints.extend([
                {"name": "belt-spine", "cells": _line_cells(anchor, direction), "attachment_port": source},
                {"name": "transfer-cell", "cells": _transfer_cells(anchor, direction), "attachment_port": source},
            ])

    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in raw_blueprints:
        blueprint = {
            "name": raw["name"], "cells": raw["cells"],
            "growth_intent": raw.get("intent") or intent,
            "recipe_flow_family": raw.get("recipe_flow_family"),
        }
        candidate_id = digest(blueprint)[:24]
        if candidate_id in seen:
            continue
        seen.add(candidate_id)
        candidate = {
            "candidate_id": candidate_id,
            "move_type": "BIRTH",
            "blueprint": blueprint,
            "attachment_port": raw.get("attachment_port") if ledger.get("entities") else None,
            "growth_intent": raw.get("intent") or intent,
            "recipe_flow_family": raw.get("recipe_flow_family"),
        }
        candidate["audit"] = audit_blueprint(
            blueprint, ledger, supported, geometry, prototype_types,
        )
        if candidate["audit"]["admitted"]:
            candidate["features"] = _features(candidate, observation, ledger)
            candidates.append(candidate)
    candidates.sort(key=lambda row: row["candidate_id"])
    return candidates


def generate_death_candidates(
    observation: dict[str, Any],
    ledger: dict[str, Any],
    curvature_sample: dict[str, Any] | None,
    thought: dict[str, Any] | None = None,
    self_cut: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Enumerate only matured authored debt whose shadow self-cut recovered the world.

    A newly materialized proposal is an experiment, not a failed product.  It
    must survive several later construction closes so the observer can compare
    its time-separated consequences with a changed world.  Old rows lacking
    cohort metadata are protected; manufacturing an age for them would be the
    same false-history error this guard exists to prevent.
    """
    ownership = observation.get("authored_units") or {}
    live_units = {
        int(row["unit_number"]) for row in observation.get("world_entities") or []
        if row.get("unit_number") is not None
    }
    by_proposal: dict[str, list[int]] = {}
    proposal_experiment_index: dict[str, int] = {}
    proposal_evaluation_state: dict[str, str] = {}
    for unit, row in ownership.items():
        proposal = str((row or {}).get("proposal_id") or "")
        number = int(unit)
        if proposal and number in live_units:
            by_proposal.setdefault(proposal, []).append(number)
            if (row or {}).get("experiment_index") is not None:
                proposal_experiment_index[proposal] = max(
                    proposal_experiment_index.get(proposal, 0),
                    int((row or {})["experiment_index"]),
                )
            proposal_evaluation_state[proposal] = str(
                (row or {}).get("evaluation_state") or "LEGACY_PROTECTED"
            )
    current_experiment = max(proposal_experiment_index.values(), default=0)
    contributions = (curvature_sample or {}).get("proposal_contributions") or {}
    protected_recipes = demanded_recipes((thought or {}).get("recipe_flow_plan"))
    entities_by_unit = {
        int(row["unit_number"]): row for row in observation.get("world_entities") or []
        if row.get("unit_number") is not None
    }
    candidates = []
    for proposal, units in by_proposal.items():
        experiment_index = proposal_experiment_index.get(proposal)
        matured_by_history = (
            experiment_index is not None
            and current_experiment - experiment_index >= EXPERIMENT_OBSERVATION_HORIZON
        )
        matured_by_world = proposal_evaluation_state.get(proposal) == "READY_FOR_REVIEW"
        if not (matured_by_history or matured_by_world):
            continue
        if self_cut is not None and proposal != str(self_cut.get("ancestor_proposal_id") or ""):
            continue
        if self_cut is not None and not self_cut.get("recoverable"):
            continue
        contribution = float(contributions.get(proposal) or 0.0)
        if contribution <= 0:
            continue
        unit_numbers = sorted(units)[:64]
        carried_recipes = {
            str(entities_by_unit[unit].get("recipe")) for unit in unit_numbers
            if unit in entities_by_unit and entities_by_unit[unit].get("recipe")
        }
        if carried_recipes.intersection(protected_recipes):
            continue
        body = {"move_type": "DEATH", "ancestor_proposal_id": proposal, "unit_numbers": unit_numbers}
        candidates.append({
            "candidate_id": digest(body)[:24],
            "move_type": "DEATH",
            "ancestor_proposal_id": proposal,
            "unit_numbers": unit_numbers,
            "curvature_contribution": contribution,
            "growth_intent": "RETIRE_HIGH_CURVATURE_DESCENDANT",
            "self_cut": self_cut,
            "audit": {"admitted": True, "guards": {
                "fin_authored": True,
                "live_units": True,
                "bounded_unit_count": 1 <= len(unit_numbers) <= 64,
                "positive_curvature": True,
                "experimental_horizon_complete": True,
                "counterfactual_recoverable": bool(self_cut is None or self_cut.get("recoverable")),
            }},
            "features": [
                min(1.0, len(unit_numbers) / 16.0), 0.0, 0.0, 0.0, 1.0,
                min(1.0, contribution),
                min(1.0, float(observation.get("entity_count") or 0) / 128.0),
                min(1.0, len(observation.get("structures") or []) / 32.0),
                min(1.0, float(observation.get("predestined_edge_count") or 0) / 128.0),
                min(1.0, float(observation.get("carrier_flux") or 0) / 20.0),
                min(1.0, len(ledger.get("open_ports") or []) / 64.0),
                min(1.0, float(observation.get("generation") or 0) / 1000.0),
            ],
        })
    candidates.sort(key=lambda row: (-float(row["curvature_contribution"]), row["candidate_id"]))
    return candidates[:8]


def _functional_connectivity(entities: list[dict[str, Any]]) -> set[tuple[int, int]]:
    """Return semantically connected functional-node pairs in one world chart."""
    if not entities:
        return set()
    parent = list(range(len(entities)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    for left in range(len(entities)):
        for right in range(left + 1, len(entities)):
            if _semantic_relation(entities[left], entities[right]):
                union(left, right)
    functional = [
        index for index, entity in enumerate(entities)
        if entity.get("recipe") or entity.get("source_resource")
        or str(entity.get("type") or "") in {"lab", "rocket-silo"}
    ]
    pairs: set[tuple[int, int]] = set()
    for offset, left in enumerate(functional):
        left_unit = int(entities[left].get("unit_number") or -(left + 1))
        for right in functional[offset + 1:]:
            if find(left) == find(right):
                right_unit = int(entities[right].get("unit_number") or -(right + 1))
                pairs.add(tuple(sorted((left_unit, right_unit))))
    return pairs


def probe_self_cut(
    observation: dict[str, Any],
    thought: dict[str, Any] | None,
    cursor: int = 0,
) -> dict[str, Any]:
    """Withhold one authored descendant in shadow and test world recovery.

    QXQ is the unchanged observed world (zero).  The removed relation is never
    physically erased during this probe.  The resulting I_X is the structured
    product of the cut: removed cells, lost relations, protected outputs, and
    residue.  PiXPi is only the inferred generator sufficient to reproduce the
    retained observation under this declared chart.
    """
    entities = [row for row in observation.get("world_entities") or [] if row.get("unit_number") is not None]
    by_unit = {int(row["unit_number"]): row for row in entities}
    ownership = observation.get("authored_units") or {}
    groups: dict[str, list[int]] = {}
    for unit, row in ownership.items():
        proposal = str((row or {}).get("proposal_id") or "")
        number = int(unit)
        if proposal and number in by_unit:
            groups.setdefault(proposal, []).append(number)
    proposals = sorted(groups)
    if not proposals:
        return {
            "schema": "fin-stationary-self-cut-v0.1",
            "status": "NO_AUTHORED_DESCENDANT_TO_CUT",
            "recoverable": False,
            "q_x_q_zero": {"world_generation": observation.get("generation")},
            "residue": ["self-action requires a Fin-authored relation"],
        }

    proposal = proposals[int(cursor) % len(proposals)]
    removed = sorted(groups[proposal])
    removed_set = set(removed)
    retained = [row for row in entities if int(row["unit_number"]) not in removed_set]
    before_pairs = _functional_connectivity(entities)
    after_pairs = _functional_connectivity(retained)
    retained_units = {int(row["unit_number"]) for row in retained}
    comparable_before = {
        pair for pair in before_pairs if pair[0] in retained_units and pair[1] in retained_units
    }
    lost_pairs = sorted(comparable_before - after_pairs)

    plan = (thought or {}).get("recipe_flow_plan") or {}
    protected_recipes = demanded_recipes(plan)
    demanded_outputs = {
        str(row.get("output")) for row in plan.get("families") or []
        if row.get("output") and float(row.get("required_output_rate") or 0.0) > 0.0
    }
    removed_recipes = sorted({
        str(by_unit[unit].get("recipe")) for unit in removed if by_unit[unit].get("recipe")
    })
    removed_sources = sorted({
        str(by_unit[unit].get("source_resource")) for unit in removed if by_unit[unit].get("source_resource")
    })
    protected = sorted(set(removed_recipes).intersection(protected_recipes))
    protected.extend(sorted(set(removed_sources).intersection(demanded_outputs)))
    protected = sorted(set(protected))
    recoverable = not lost_pairs and not protected
    residue = []
    if lost_pairs:
        residue.append("cut destroys semantic connectivity among retained functional nodes")
    if protected:
        residue.append("cut removes capacity demanded by the present recipe-flow frontier")
    if not residue:
        residue.append("withheld descendant is recoverable in the present shadow chart")
    cut_product = {
        "removed_units": removed,
        "lost_functional_pairs": [list(pair) for pair in lost_pairs],
        "protected_outputs_or_recipes": protected,
        "retained_functional_pairs": len(after_pairs),
    }
    body = {
        "ancestor_proposal_id": proposal,
        "generation": observation.get("generation"),
        "cut_product": cut_product,
    }
    return {
        "schema": "fin-stationary-self-cut-v0.1",
        "cut_id": digest(body),
        "status": "RECOVERED_IN_SHADOW" if recoverable else "CUT_CARRIED_NOT_REALIZED",
        "ancestor_proposal_id": proposal,
        "recoverable": recoverable,
        "q_x_q_zero": {
            "role": "observed Factorio reservoir/world",
            "world_generation": observation.get("generation"),
            "world_mutated_by_probe": False,
        },
        "i_x_product": cut_product,
        "pi_x_pi": {
            "role": "inferred generator sufficient for the retained observation",
            "absolute_truth_claimed": False,
            "residue_bearing": True,
        },
        "sign_law": "PiXPi and I_X may exchange +1/-1 under observer orientation; QXQ remains zero",
        "residue": residue,
    }


def yield_candidate(observation: dict[str, Any], ledger: dict[str, Any]) -> dict[str, Any]:
    body = {"move_type": "YIELD", "generation": int(observation.get("generation") or 0)}
    return {
        "candidate_id": digest(body)[:24],
        "move_type": "YIELD",
        "growth_intent": "OBSERVE_MORE_GAME_TIME",
        "audit": {"admitted": True, "guards": {"world_unchanged": True}},
        "features": [
            0.0, 0.0, 0.0, 0.0, 0.0, 1.0,
            min(1.0, float(observation.get("entity_count") or 0) / 128.0),
            min(1.0, len(observation.get("structures") or []) / 32.0),
            min(1.0, float(observation.get("predestined_edge_count") or 0) / 128.0),
            min(1.0, float(observation.get("carrier_flux") or 0) / 20.0),
            min(1.0, len(ledger.get("open_ports") or []) / 64.0),
            min(1.0, float(observation.get("generation") or 0) / 1000.0),
        ],
    }


def material_feasible(candidate: dict[str, Any], thought: dict[str, Any] | None) -> bool:
    if candidate.get("move_type", "BIRTH") != "BIRTH":
        return True
    if not thought:
        return True
    available = thought.get("available_inventory") or {}
    item_for_entity = {
        str(row.get("entity_name")): str(row.get("item_name"))
        for row in (thought.get("factorio_law") or {}).get("placeables") or []
        if row.get("entity_name") and row.get("item_name")
    }
    required: dict[str, int] = {}
    for cell in candidate.get("blueprint", {}).get("cells") or []:
        item = item_for_entity.get(str(cell.get("entity_name")), str(cell.get("entity_name")))
        required[item] = required.get(item, 0) + 1
    return all(int(available.get(item) or 0) >= count for item, count in required.items())


class BlueprintScorer(nn.Module):
    def __init__(self, hidden: int = 48) -> None:
        super().__init__()
        self.network = nn.Sequential(nn.Linear(FEATURE_DIM, hidden), nn.Tanh(), nn.Linear(hidden, hidden), nn.Tanh(), nn.Linear(hidden, 1))

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        if features.ndim != 2 or features.shape[1] != FEATURE_DIM:
            raise ValueError(f"expected [candidates, {FEATURE_DIM}]")
        return self.network(features).squeeze(1)


class CurvatureField:
    """Factorio-bound instance of PIE_v1.0's coupled mismatch field."""
    def __init__(self, matrix: list[list[float]] | None = None) -> None:
        size = len(HESSIAN_AXES)
        initial = matrix or [[1.0 if i == j else 0.0 for j in range(size)] for i in range(size)]
        self.matrix = self._positive_definite(initial)

    @staticmethod
    def _positive_definite(matrix: list[list[float]], floor: float = 1e-3) -> list[list[float]]:
        """Close the Hessian back onto the SPD cone and retain unit diagonal."""
        tensor = torch.tensor(matrix, dtype=torch.float64)
        tensor = 0.5 * (tensor + tensor.T)
        values, vectors = torch.linalg.eigh(tensor)
        tensor = vectors @ torch.diag(torch.clamp(values, min=floor)) @ vectors.T
        diagonal = torch.sqrt(torch.clamp(torch.diag(tensor), min=floor))
        tensor = tensor / diagonal[:, None] / diagonal[None, :]
        return [[float(value) for value in row] for row in tensor.tolist()]

    def collide(self, mismatch: list[float], gain: float = 0.05) -> dict[str, Any]:
        size = len(HESSIAN_AXES)
        before = [row[:] for row in self.matrix]
        for i in range(size):
            for j in range(i + 1, size):
                step = max(-0.05, min(0.05, gain * mismatch[i] * mismatch[j]))
                self.matrix[i][j] = self.matrix[j][i] = round(max(-0.6, min(0.6, self.matrix[i][j] + step)), 6)
        self.matrix = self._positive_definite(self.matrix)
        interface_before = math.sqrt(sum(before[i][j] ** 2 for i in range(size) for j in range(size) if i != j))
        interface_after = math.sqrt(sum(self.matrix[i][j] ** 2 for i in range(size) for j in range(size) if i != j))
        return {
            "axes": list(HESSIAN_AXES), "mismatch": mismatch,
            "interface_norm_before": round(interface_before, 6),
            "interface_norm_after": round(interface_after, 6),
            "matrix": self.matrix,
        }

    def save(self, path: Path | None = None) -> None:
        path = path or CURVATURE_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"schema": "fin-factorio-curvature-v0.1", "axes": HESSIAN_AXES, "matrix": self.matrix}, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path | None = None) -> "CurvatureField":
        path = path or CURVATURE_PATH
        if not path.exists():
            return cls()
        return cls(json.loads(path.read_text(encoding="utf-8"))["matrix"])


def metrics(observation: dict[str, Any]) -> list[float]:
    return [
        float(observation.get("entity_count") or 0),
        float(len(observation.get("structures") or [])),
        float(observation.get("predestined_edge_count") or 0),
        float(observation.get("carrier_flux") or 0),
        float(observation.get("generation") or 0),
        1.0 if (observation.get("last_ferment") or {}).get("decision") == "SEATED" else 0.0,
        float(observation.get("tick") or 0),
        float(sum(float(row.get("flow_items") or 0) for row in observation.get("structures") or [])),
    ]


@dataclass
class Pending:
    proposal_id: str
    terminal_unit: int
    opened_at: float
    observation_before: dict[str, Any]
    ledger: dict[str, Any]
    candidates: list[dict[str, Any]]
    selected_index: int
    projection: dict[str, Any]
    move_type: str = "BIRTH"
    F_before: float = 0.0
    throughput_before: float = 0.0
    pressure_receipt: dict[str, Any] | None = None
    policy_trace: list[dict[str, Any]] | None = None

    def json(self) -> dict[str, Any]:
        return self.__dict__


class FactoryOrchestrator:
    STAGE_ORDER = [
        "world_lane_observe", "observer_lane_sort_2", "observer_lane_generate_2",
        "shadow_audit", "observer_local_hessian", "world_project_ghosts",
        "world_ferment", "world_close", "matched_second_order_transport",
        "temporal_causal_audit", "curvature_energy", "throughput_floor",
        "hessian_debauchery", "observer_close",
        "conditional_successor_compile",
    ]

    def __init__(
        self,
        client: Any,
        *,
        interval: float = 1.0,
        seed: int = 11,
        metabolism: CurvatureMetabolism | None = None,
        curvature: CurvatureField | None = None,
        progress: Callable[[str, dict[str, Any]], None] | None = None,
        array_runtime: Any | None = None,
    ) -> None:
        self.client = client
        self.interval = interval
        self.progress = progress
        self.array_runtime = array_runtime
        self.continuation_lineage: dict[str, Any] = {}
        if self.array_runtime is None:
            self._stage("INITIALIZE_LEGACY_CORTEX_ANCESTRY_PATH")
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model = FactorioCortex(seed=seed).to(self.device)
            self.optimizer = torch.optim.AdamW(self.model.parameters(), lr=8e-4)
            load_path = CHECKPOINT_PATH if CHECKPOINT_PATH.exists() else SEED_CHECKPOINT_PATH
            if load_path.exists():
                payload = self.model.load_checkpoint(load_path, optimizer=self.optimizer)
                self.continuation_lineage = dict(payload.get("lineage") or {})
                self.continuation_lineage["loaded_checkpoint"] = str(load_path.resolve())
                self.continuation_lineage["live_successor_checkpoint"] = str(CHECKPOINT_PATH.resolve())
            self.model.eval()
        else:
            # The resident decision edge belongs to the typed dual-Qwen array.
            # The 749k cortex remains on disk as recoverable ancestry/training
            # material and is deliberately not initialized as a live selector.
            self._stage("BIND_RESIDENT_DUAL_QWEN_ARRAY")
            self.device = torch.device("cpu")
            self.model = None
            self.optimizer = None
        self.generator = torch.Generator(device="cpu").manual_seed(seed)
        self.curvature = curvature or CurvatureField.load()
        self.metabolism = metabolism or CurvatureMetabolism()
        self.reasoning = ReasoningBoundary(client)
        self.growth = GrowthPlanner(client)
        self.causal = TemporalCausalMonitor()
        self.pending: dict[str, Pending] = {}
        self.rejections: dict[str, dict[str, str]] = {}
        self.quiescent_worlds: set[str] = set()
        self.metabolic_pending: dict[str, dict[str, Any]] = {}
        # A retained experimental birth is not evidence after one temporal
        # sample.  It stays here while later cohorts perturb the same world;
        # only the cohort horizon promotes it into metabolic_pending, where
        # consequence can update the cortex.
        self.deferred_metabolic: dict[str, list[dict[str, Any]]] = {}
        # Causal evidence belongs to the proposal across many time-separated
        # world samples. A useful miner may move ore once and then clog; that
        # first real gain must still exist when the three-cohort audit matures.
        self.proposal_progress: dict[str, dict[str, Any]] = {}
        self.self_cut_cursor = 0
        self.exploration_cursor = 0
        self.low_curvature_parents = recover_low_curvature_parents()
        self._stage("RECOVER_OBSERVER_STATE")
        raw: dict[str, Any] = {}
        if STATE_PATH.exists():
            raw = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            self.pending = {key: Pending(**value) for key, value in (raw.get("pending") or {}).items()}
            self.rejections = {
                key: {str(candidate): str(reason) for candidate, reason in value.items()}
                for key, value in (raw.get("rejections") or {}).items()
            }
            self.quiescent_worlds = set(raw.get("quiescent_worlds") or [])
            self.metabolic_pending = raw.get("metabolic_pending") or {}
            self.deferred_metabolic = {
                str(key): list(value or [])
                for key, value in (raw.get("deferred_metabolic") or {}).items()
            }
            self.proposal_progress = {
                str(key): dict(value or {})
                for key, value in (raw.get("proposal_progress") or {}).items()
            }
            self.self_cut_cursor = int(raw.get("self_cut_cursor") or 0)
            self.exploration_cursor = int(raw.get("exploration_cursor") or 0)
        self.causal_features: dict[str, list[float]] = raw.get("causal_features") or {}
        self.previous_health: dict[str, Any] | None = None
        if HEALTH_PATH.exists():
            try:
                self.previous_health = json.loads(HEALTH_PATH.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self.previous_health = None
        self._stage("READY")

    def _stage(self, name: str, **detail: Any) -> None:
        if self.progress is not None:
            self.progress(name, detail)

    def _save_state(self) -> None:
        RUN_DIR.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps({
            "schema": "fin-factorio-observer-state-v0.1",
            "pending": {key: value.json() for key, value in self.pending.items()},
            "rejections": self.rejections,
            "quiescent_worlds": sorted(self.quiescent_worlds),
            "causal_features": self.causal_features,
            "metabolic_pending": self.metabolic_pending,
            "deferred_metabolic": self.deferred_metabolic,
            "proposal_progress": self.proposal_progress,
            "self_cut_cursor": self.self_cut_cursor,
            "exploration_cursor": self.exploration_cursor,
        }, indent=2) + "\n", encoding="utf-8")

    def _write_health(
        self, terminal: int, observation: dict[str, Any], thought: dict[str, Any],
    ) -> None:
        """Publish one bounded, current syndrome instead of requiring log archaeology."""
        key = str(terminal)
        array_pending = (
            self.array_runtime.pending.get(key)
            if self.array_runtime is not None else None
        )
        health = compile_runtime_syndrome(
            observation,
            thought,
            previous=self.previous_health,
            world_pending=(
                key in self.pending
                or array_pending is not None
                or int(observation.get("pending_structures") or 0) > 0
            ),
            metabolic_pending=(
                key in self.metabolic_pending
                or bool(self.deferred_metabolic.get(key))
            ),
        )
        health["observed_at_unix"] = time.time()
        checkpoint_state: dict[str, Any]
        if self.array_runtime is not None:
            checkpoint_state = {
                "resident_generator": "Q_sys||Q_dom",
                "guard_identities": [
                    asdict(row) for row in self.array_runtime.harness.identities
                ],
                "legacy_factorio_cortex_live_selector": False,
            }
        else:
            checkpoint_state = {
                "checkpoint": str(CHECKPOINT_PATH),
                "checkpoint_bytes": CHECKPOINT_PATH.stat().st_size if CHECKPOINT_PATH.exists() else None,
                "checkpoint_mtime_ns": CHECKPOINT_PATH.stat().st_mtime_ns if CHECKPOINT_PATH.exists() else None,
                "legacy_factorio_cortex_live_selector": True,
            }
        health["observer"] = {
            **health["observer"],
            "open_proposal_id": (
                self.pending[key].proposal_id if key in self.pending
                else array_pending.proposal_id if array_pending is not None
                else None
            ),
            "metabolic_proposal_id": (
                (self.metabolic_pending.get(key) or {}).get("proposal_id")
                or ((self.deferred_metabolic.get(key) or [{}])[0]).get("proposal_id")
            ),
            **checkpoint_state,
        }
        temporary = HEALTH_PATH.with_suffix(".tmp")
        HEALTH_PATH.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps(health, indent=2) + "\n", encoding="utf-8")
        temporary.replace(HEALTH_PATH)
        self.previous_health = health

    def _train_world_refutation(
        self,
        candidates: list[dict[str, Any]],
        selected_index: int,
        *,
        reward: float = -1.0,
        observation: dict[str, Any] | None = None,
        thought: dict[str, Any] | None = None,
        ledger: dict[str, Any] | None = None,
        policy_trace: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """A Factorio pullback trains the typed specialist, not a float scorer."""
        if policy_trace:
            traces = [EncodedTrajectory.from_json(row) for row in policy_trace]
        else:
            traces = [
                self.model.codec.trajectory(observation or {}, thought, ledger, row)
                for row in candidates
            ]
        update = self.model.learn_trace(traces, selected_index, reward, self.optimizer)
        CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.model.save_checkpoint(
            CHECKPOINT_PATH,
            optimizer=self.optimizer,
            lineage=self.continuation_lineage,
            metrics={"last_world_refutation": update},
        )
        selected = candidates[int(selected_index)]
        append_jsonl(CHECKPOINT_PATH.parent / "factorio-cortex-online-trajectories.jsonl", {
            "schema": "fin-factorio-cortex-online-trajectory-v0.1",
            "typed_chart": typed_factorio_chart(observation or {}, thought, ledger),
            "action": selected.get("blueprint") or {
                "move_type": selected.get("move_type"),
                "unit_numbers": selected.get("unit_numbers") or [],
            },
            "candidate_id": selected.get("candidate_id"),
            "reward": float(reward),
            "world_close": "PULLED_BACK",
            "encoded": traces[int(selected_index)].json(),
        })
        return {
            **update,
            "checkpoint": str(CHECKPOINT_PATH),
            "law": "world refutation debits a paper-lawful candidate by training its exact typed world-action trajectory",
            "parent_recovery": self.model.recoverability_receipt(),
            "holonomy": self.model.holonomy_receipt(traces, selected_index),
        }

    def _reconcile_timebase(self, terminal: int, restored_tick: int) -> None:
        """A restored save cannot close transactions opened in its future."""
        key = str(terminal)
        changed = self.metabolism.reconcile_timebase(terminal, restored_tick)
        pending = self.metabolic_pending.get(key)
        if pending and int(pending.get("seated_tick") or 0) > int(restored_tick):
            append_jsonl(RECEIPTS_PATH, {
                "schema": "fin-factorio-metabolic-timebase-pullback-v0.1",
                "terminal_unit": terminal,
                "proposal_id": pending.get("proposal_id"),
                "pressure_id": pending.get("pressure_id"),
                "pressure_receipt": pending.get("pressure_receipt"),
                "seated_tick": pending.get("seated_tick"),
                "restored_tick": int(restored_tick),
                "observer_close": "FUTURE_METABOLIC_TRANSACTION_PULLED_BACK",
                "torch_update": "NONE_SAVE_RESTORE_IS_NOT_ACTION_EVIDENCE",
                "action_trace": {
                    "pressure_id": pending.get("pressure_id"),
                    "selected_candidate_id": pending.get("candidate_id"),
                    "world_projection": (pending.get("world_close") or {}).get("decision"),
                    "metabolic_close": "PULLED_BACK_BY_SAVE_TIMEBASE",
                },
                "transaction": "CLOSED_WITH_RECOVERABLE_RESIDUE",
            })
            del self.metabolic_pending[key]
            changed = True
        deferred = self.deferred_metabolic.get(key) or []
        retained_deferred = [
            row for row in deferred
            if int(row.get("seated_tick") or 0) <= int(restored_tick)
        ]
        for row in deferred:
            if row in retained_deferred:
                continue
            append_jsonl(RECEIPTS_PATH, {
                "schema": "fin-factorio-metabolic-timebase-pullback-v0.1",
                "terminal_unit": terminal,
                "proposal_id": row.get("proposal_id"),
                "pressure_id": row.get("pressure_id"),
                "seated_tick": row.get("seated_tick"),
                "restored_tick": int(restored_tick),
                "observer_close": "FUTURE_EXPERIMENTAL_TRANSACTION_PULLED_BACK",
                "torch_update": "NONE_SAVE_RESTORE_IS_NOT_ACTION_EVIDENCE",
                "transaction": "CLOSED_WITH_RECOVERABLE_RESIDUE",
            })
            changed = True
        if retained_deferred:
            self.deferred_metabolic[key] = retained_deferred
        elif key in self.deferred_metabolic:
            del self.deferred_metabolic[key]
        if changed:
            self._save_state()

    def _queue_metabolic(
        self,
        terminal: int,
        proposal_id: str,
        candidate: dict[str, Any],
        candidates: list[dict[str, Any]],
        selected_index: int,
        *,
        F_before: float,
        throughput_before: float,
        seated_tick: int,
        world_close: dict[str, Any],
        pressure_receipt: dict[str, Any] | None,
        policy_trace: list[EncodedTrajectory] | None = None,
    ) -> None:
        key = str(terminal)
        row = {
            "proposal_id": proposal_id,
            "candidate_id": candidate["candidate_id"],
            "move_type": candidate.get("move_type") or "BIRTH",
            "policy_trace": [row.json() for row in (policy_trace or [])],
            "selected_index": selected_index,
            "F_before": F_before,
            "comparison_hessian": [row[:] for row in self.curvature.matrix],
            "throughput_before": throughput_before,
            "seated_tick": seated_tick,
            "world_close": world_close,
            "pressure_receipt": pressure_receipt,
            "pressure_id": (pressure_receipt or {}).get("pressure_id"),
            "demand_satisfied_before": float(
                (((pressure_receipt or {}).get("recipe_flow_metrics") or {}).get("satisfied_demand_rate") or 0.0)
            ),
            "action": candidate.get("blueprint") or {
                "unit_numbers": candidate.get("unit_numbers") or [],
                "ancestor_proposal_id": candidate.get("ancestor_proposal_id"),
            },
        }
        experimental = (
            str((world_close or {}).get("evaluation_state") or "") == "OBSERVING"
            and int((world_close or {}).get("experiment_index") or 0) > 0
        )
        if experimental:
            experiment_index = int(world_close.get("experiment_index") or 0)
            row["evaluation_after_experiment"] = int(
                world_close.get("evaluation_after_experiment")
                or experiment_index + EXPERIMENT_OBSERVATION_HORIZON
            )
            self.deferred_metabolic.setdefault(key, []).append(row)
        else:
            self.metabolic_pending[key] = row
        self._save_state()

    @staticmethod
    def _experiment_sequence(observation: dict[str, Any]) -> int:
        """Recover the latest seated experiment from the world, not wall time."""
        indices = [int(((observation.get("last_ferment") or {}).get("experiment_index") or 0))]
        for metadata in (observation.get("authored_units") or {}).values():
            indices.append(int((metadata or {}).get("experiment_index") or 0))
        return max(indices or [0])

    def _accumulate_proposal_progress(self, transition: dict[str, Any]) -> None:
        """Carry attributed material events until their cohort audit matures."""
        changed = False
        for proposal_id, credit in (transition.get("proposal_credit") or {}).items():
            weighted = float(credit.get("depth_weighted_crafts") or 0.0) + float(
                credit.get("depth_weighted_material_gain") or 0.0
            )
            material = float(credit.get("material_stock_gain") or 0.0)
            crafts = float(credit.get("completed_crafts") or 0.0)
            if weighted <= 0 and material <= 0 and crafts <= 0:
                continue
            row = self.proposal_progress.setdefault(str(proposal_id), {
                "first_tick": int(transition.get("tick_after") or 0),
                "last_tick": int(transition.get("tick_after") or 0),
                "completed_crafts": 0.0,
                "depth_weighted_crafts": 0.0,
                "material_stock_gain": 0.0,
                "depth_weighted_material_gain": 0.0,
                "items_gained": {},
                "causal_cells": [],
                "event_count": 0,
            })
            row["last_tick"] = int(transition.get("tick_after") or row.get("last_tick") or 0)
            row["completed_crafts"] = float(row.get("completed_crafts") or 0.0) + crafts
            row["depth_weighted_crafts"] = float(row.get("depth_weighted_crafts") or 0.0) + float(
                credit.get("depth_weighted_crafts") or 0.0
            )
            row["material_stock_gain"] = float(row.get("material_stock_gain") or 0.0) + material
            row["depth_weighted_material_gain"] = float(row.get("depth_weighted_material_gain") or 0.0) + float(
                credit.get("depth_weighted_material_gain") or 0.0
            )
            row["event_count"] = int(row.get("event_count") or 0) + 1
            items = row.setdefault("items_gained", {})
            for name, count in (credit.get("items_gained") or {}).items():
                items[str(name)] = float(items.get(str(name)) or 0.0) + float(count or 0.0)
            cells = row.setdefault("causal_cells", [])
            known = {digest(cell) for cell in cells}
            for cell in credit.get("causal_cells") or []:
                identity = digest(cell)
                if identity not in known:
                    cells.append(cell)
                    known.add(identity)
            changed = True
        if changed:
            self._save_state()

    def _resolve_deferred_metabolic(
        self,
        terminal: int,
        observation: dict[str, Any],
        transition: dict[str, Any],
        sample: dict[str, Any],
    ) -> None:
        """Admit at most one matured experimental cohort to learning per cycle.

        World construction may close immediately, but causal credit waits until
        enough later, independent construction cohorts have perturbed the same
        world.  This separates "Factorio accepted the ghosts" from "the built
        structure had an observed consequence."
        """
        key = str(terminal)
        if key in self.metabolic_pending:
            return
        queue = self.deferred_metabolic.get(key) or []
        if not queue:
            return
        sequence = self._experiment_sequence(observation)
        ready_index = next((
            index for index, row in enumerate(queue)
            if sequence >= int(
                row.get("evaluation_after_experiment")
                or int(((row.get("world_close") or {}).get("experiment_index") or 0))
                + EXPERIMENT_OBSERVATION_HORIZON
            )
        ), None)
        if ready_index is None:
            return
        row = queue.pop(ready_index)
        if queue:
            self.deferred_metabolic[key] = queue
        else:
            self.deferred_metabolic.pop(key, None)
        self.metabolic_pending[key] = row
        self._save_state()
        self._resolve_metabolic(terminal, transition, sample)

    def _open(
        self, terminal: int, observation: dict[str, Any],
        thought: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        ledger = sort_world(observation)
        baseline = self.metabolism.latest.get(str(terminal))
        if baseline is None:
            baseline_key = digest({"curvature_baseline_required": ledger["fingerprint"]})
            if baseline_key not in self.quiescent_worlds:
                append_jsonl(RECEIPTS_PATH, {
                    "schema": "fin-factorio-curvature-baseline-open-v0.1",
                    "terminal_unit": terminal,
                    "tick": observation.get("tick"),
                    "observer_close": "WAITING_FOR_FIRST_TIME_SEPARATED_CURVATURE_SAMPLE",
                })
                self.quiescent_worlds.add(baseline_key)
                self._save_state()
            return None
        aligned_F_before = (
            curvature_energy(
                vector_with_recipe_flow(list(baseline["vector"]), (thought or {}).get("recipe_flow_plan")),
                self.curvature.matrix,
            )
            if baseline.get("vector") is not None else float(baseline.get("F") or 0.0)
        )
        cortex_generation: dict[str, Any]
        if (thought or {}).get("factorio_law"):
            supported = set(SUPPORTED)
            geometry: dict[str, tuple[float, float]] = {name: (1.0, 1.0) for name in SUPPORTED}
            prototype_types: dict[str, str] = {}
            for row in ((thought or {}).get("factorio_law") or {}).get("placeables") or []:
                if not row.get("entity_name"):
                    continue
                name = str(row["entity_name"])
                supported.add(name)
                geometry[name] = (float(row.get("tile_width") or 1), float(row.get("tile_height") or 1))
                if row.get("entity_type"):
                    prototype_types[name] = str(row["entity_type"])

            def cortex_audit(blueprint: dict[str, Any]) -> dict[str, Any]:
                return audit_blueprint(blueprint, ledger, supported, geometry, prototype_types)

            exploration_index = self.exploration_cursor
            self.exploration_cursor += 1
            births, cortex_generation = self.model.generate_candidates(
                observation, thought or {}, ledger, cortex_audit,
                # Semantic connection is an observed hypothesis now, not a
                # prerequisite.  The generator may nucleate a separate local
                # experiment; topology and recipe-flow telemetry retain what
                # the resulting world actually connects.
                local_relation=None,
                experiences=self.growth.library.templates() + [
                    row for row in self.low_curvature_parents
                    if row.get("source") == "RECOVERABLE_CAUSAL_COMPONENT"
                ],
                # Prefer more real, retained world iterations over an expensive
                # eight-way shadow tournament.  Experimental cohorts now carry
                # incomplete structure safely, so two diverse faces per world
                # cut supply enough selection while cutting Generate_2 latency
                # by roughly four.  Factorio consequence—not shadow breadth—
                # supplies the missing information.
                attempts=CORTEX_CANDIDATES_PER_WORLD_ITERATION,
                seed=(
                    int(observation.get("generation") or 0)
                    + 11
                    + exploration_index * 104729
                ),
            )
            cortex_generation["exploration_index"] = exploration_index
            cortex_generation["exploration_law"] = (
                "unchanged world geometry does not imply unchanged proposal; "
                "each carried pullback advances a persistent stochastic self-cut"
            )
            self._stage("GENERATE_2_COMPLETE", terminal=terminal, admitted=len(births))
        else:
            # Compatibility for bounded unit tests and old transport clients.
            # The live Factorio lane always supplies factorio_law and therefore
            # never enters the handwritten legacy generator.
            births = generate_blueprints(
                observation,
                ledger,
                demonstrations=self.growth.library.templates() + self.low_curvature_parents,
                thought=thought,
            )
            cortex_generation = {
                "schema": "fin-factorio-cortex-generate-v0.1",
                "authorship": "LEGACY_ONLY_NO_TYPED_FACTORIO_LAW",
                "shadow_admitted": len(births),
            }
        recipe_plan = (thought or {}).get("recipe_flow_plan") or {}
        if recipe_plan.get("requires_yield"):
            # The cortex may expose counterfactual faces while thinking, but a
            # frontier that cannot bottom out in unlocked recipes, present
            # resources, or existing production has no recoverable projection.
            # Carrying that typed residue is the sole lawful world action.
            births = []
        self_cut = probe_self_cut(observation, thought, self.self_cut_cursor)
        if self_cut.get("ancestor_proposal_id"):
            self.self_cut_cursor += 1
        deaths = [] if recipe_plan.get("requires_yield") else generate_death_candidates(
            observation, ledger, baseline, thought, self_cut,
        )
        generated = births + deaths + [yield_candidate(observation, ledger)]
        feasible = [row for row in generated if material_feasible(row, thought)]
        selection_surface = feasible or generated
        fingerprint = ledger["fingerprint"]
        rejection_frame = ledger.get("geometry_fingerprint") or fingerprint
        pressure_receipt = (thought or {}).get("pressure_receipt") or {
            "schema": "fin-causal-pressure-v0.1",
            "pressure_id": digest({"world": fingerprint, "intent": (thought or {}).get("intent")}),
            "intent": (thought or {}).get("intent"),
        }
        pressure_fingerprint = digest({"world": fingerprint, "pressure_id": pressure_receipt.get("pressure_id")})
        rejected = self.rejections.get(rejection_frame) or {}
        candidates = [row for row in selection_surface if row["candidate_id"] not in rejected]
        # YIELD carries residue when no admitted action exists; it must not
        # compete with a lawful birth/death. Otherwise player-authored progress
        # can lower global F while Fin does nothing and falsely train YIELD.
        if not recipe_plan.get("requires_yield"):
            actionable = [row for row in candidates if (row.get("move_type") or "BIRTH") != "YIELD"]
            if actionable:
                candidates = actionable
        if not candidates:
            if pressure_fingerprint not in self.quiescent_worlds:
                append_jsonl(RECEIPTS_PATH, {
                    "schema": "fin-factory-observer-receipt-v0.1", "stage_order": self.STAGE_ORDER,
                    "terminal_unit": terminal, "observer_close": "NO_ADMITTED_SHADOW_PLAN",
                    "world_fingerprint": fingerprint, "tick": observation.get("tick"),
                    "generated": len(generated), "world_rejected": len(rejected),
                    "material_feasible": len(feasible),
                    "pressure_id": pressure_receipt.get("pressure_id"),
                    "pressure_receipt": pressure_receipt,
                    "growth_thought": self._thought_receipt(thought),
                    "stationary_self_cut": self_cut,
                })
                self.quiescent_worlds.add(pressure_fingerprint)
                self._save_state()
            return None
        with torch.no_grad():
            logits, policy_trace = self.model.score_candidates(observation, thought, ledger, candidates)
            probabilities = torch.softmax(logits, dim=0)
            selected = int(torch.multinomial(probabilities.detach().cpu(), 1, generator=self.generator).item())
            holonomy = self.model.holonomy_receipt(policy_trace, selected)
        candidate = candidates[selected]
        proposal_id = secrets.token_hex(16)
        move_type = candidate.get("move_type") or "BIRTH"
        if move_type == "YIELD":
            self._queue_metabolic(
                terminal, proposal_id, candidate, candidates, selected,
                F_before=aligned_F_before,
                throughput_before=float(baseline.get("credited_throughput") or 0.0),
                seated_tick=int(observation.get("tick") or 0),
                world_close={"decision": "SEATED", "action": "YIELD"},
                pressure_receipt=pressure_receipt,
                policy_trace=policy_trace,
            )
            append_jsonl(RECEIPTS_PATH, {
                "schema": "fin-factory-metabolic-open-v0.1",
                "terminal_unit": terminal, "proposal_id": proposal_id,
                "pressure_id": pressure_receipt.get("pressure_id"),
                "pressure_receipt": pressure_receipt,
                "move_type": "YIELD", "selected_candidate": candidate,
                "generate_2": {
                    "candidate_count": len(generated),
                    "birth_count": len(births),
                    "death_count": len(deaths),
                    "material_feasible_count": len(feasible),
                    "available_after_world_pullbacks": len(candidates),
                    "stationary_self_cut": self_cut,
                    "cortex_generation": cortex_generation,
                },
                "F_before": aligned_F_before,
                "throughput_before": baseline.get("credited_throughput"),
                "multi_faceted_holonomy": holonomy,
                "action_trace": {
                    "pressure_id": pressure_receipt.get("pressure_id"),
                    "selected_candidate_id": candidate["candidate_id"],
                    "world_projection": "SEATED_YIELD",
                    "metabolic_close": "PENDING",
                },
                "transaction": "OPEN_UNTIL_NEXT_CAUSAL_SAMPLE",
            })
            return {"decision": "SEATED", "action": "YIELD", "proposal_id": proposal_id}
        try:
            if move_type == "DEATH":
                projection = self.client.deconstruct(
                    terminal, int(observation["generation"]), candidate["unit_numbers"],
                    reason="SELF_CUT_RECOVERED_IN_SHADOW_RETIRE_DESCENDANT", proposal_id=proposal_id,
                )
            else:
                projection = self.client.project_blueprint(
                    terminal, int(observation["generation"]), candidate["blueprint"], proposal_id
                )
        except RuntimeError as error:
            reason = str(error)
            if reason.strip().lower() == "stale generation":
                # The world changed between observation and projection. This is
                # a frame/rebase event, not evidence against the candidate.
                # Preserve the candidate class, obtain fresh coordinates next
                # cycle, and do not touch either rejection memory or weights.
                append_jsonl(RECEIPTS_PATH, {
                    "schema": "fin-factorio-world-frame-rebase-v0.1",
                    "terminal_unit": terminal,
                    "proposal_id": proposal_id,
                    "pressure_id": pressure_receipt.get("pressure_id"),
                    "candidate_id": candidate["candidate_id"],
                    "observed_generation": observation.get("generation"),
                    "world_close": {"decision": "REBASE", "reason": reason},
                    "observer_close": "STALE_WORLD_REBASE",
                    "torch_update": "NONE_FRAME_CHANGE_IS_NOT_ACTION_EVIDENCE",
                    "next_action": "REOBSERVE_REGENERATE_REPROJECT",
                    "transaction": "CLOSED_WITH_RECOVERABLE_RESIDUE",
                })
                return None
            # Factorio is the final law oracle. A shadow-admitted geometry can
            # still violate prototype collision boxes. Close that branch as a
            # durable pullback and train against it instead of retrying forever.
            self.rejections.setdefault(rejection_frame, {})[candidate["candidate_id"]] = reason
            torch_update = self._train_world_refutation(
                candidates, selected,
                observation=observation, thought=thought, ledger=ledger,
                policy_trace=[row.json() for row in policy_trace],
            )
            ancestry = {
                "schema": "fin-blueprint-ancestry-v0.1", "proposal_id": proposal_id,
                "pressure_id": pressure_receipt.get("pressure_id"),
                "pressure_receipt": pressure_receipt,
                "candidate_id": candidate["candidate_id"],
                "move_type": move_type,
                "action": candidate.get("blueprint") or {"unit_numbers": candidate.get("unit_numbers") or []},
                "parent_world": fingerprint, "child_world": fingerprint,
                "world_close": {"decision": "PULLED_BACK", "reason": reason}, "seated": False,
            }
            append_jsonl(ANCESTRY_PATH, ancestry)
            append_jsonl(RECEIPTS_PATH, {
                "schema": "fin-factory-observer-close-v0.1", "stage_order": self.STAGE_ORDER,
                "terminal_unit": terminal, "proposal_id": proposal_id,
                "pressure_id": pressure_receipt.get("pressure_id"),
                "pressure_receipt": pressure_receipt,
                "world_lane_before": observation, "sort_2": ledger,
                "generate_2": {"candidate_count": len(generated)},
                "growth_thought": self._thought_receipt(thought),
                "stationary_self_cut": self_cut,
                "shadow_audit": candidate["audit"], "selected_candidate": candidate,
                "world_close": {"decision": "PULLED_BACK", "reason": reason},
                "torch_update": torch_update,
                "observer_close": "WORLD_PROJECTION_PULLBACK", "transaction": "CLOSED",
                "action_trace": {
                    "pressure_id": pressure_receipt.get("pressure_id"),
                    "selected_candidate_id": candidate["candidate_id"],
                    "world_projection": "PULLED_BACK",
                    "metabolic_close": "NEGATIVE_WORLD_REFUTATION",
                },
                "ancestry": ancestry,
            })
            self._save_state()
            return None
        pending = Pending(
            proposal_id, terminal, time.time(), observation, ledger, candidates, selected, projection,
            move_type=move_type,
            F_before=aligned_F_before,
            throughput_before=float(baseline.get("credited_throughput") or 0.0),
            pressure_receipt=pressure_receipt,
            policy_trace=[row.json() for row in policy_trace],
        )
        self.reasoning.inspect(
            terminal,
            observation,
            unavailable=(projection.get("effect") or {}).get("unavailable_materials") or [],
        )
        self.pending[str(terminal)] = pending
        self._save_state()
        append_jsonl(RECEIPTS_PATH, {
            "schema": "fin-factory-observer-open-v0.1", "stage_order": self.STAGE_ORDER,
            "terminal_unit": terminal, "proposal_id": proposal_id,
            "pressure_id": pressure_receipt.get("pressure_id"),
            "pressure_receipt": pressure_receipt,
            "world_lane_before": observation, "sort_2": ledger,
            "generate_2": {
                "candidate_count": len(generated), "available_after_world_pullbacks": len(candidates),
                "birth_count": len(births), "death_count": len(deaths),
                "material_feasible_count": len(feasible),
                "candidate_ids": [row["candidate_id"] for row in candidates],
                "growth_thought": self._thought_receipt(thought),
                "stationary_self_cut": self_cut,
                "cortex_generation": cortex_generation,
            },
            "shadow_audit": candidate["audit"], "selected_candidate": candidate,
            "selection_probability": float(probabilities[selected].detach().cpu()), "world_projection": projection,
            "multi_faceted_holonomy": holonomy,
            "action_trace": {
                "pressure_id": pressure_receipt.get("pressure_id"),
                "selected_candidate_id": candidate["candidate_id"],
                "world_projection": "OPEN",
                "metabolic_close": "PENDING",
            },
            "transaction": "OPEN",
        })
        return projection

    @staticmethod
    def _thought_receipt(thought: dict[str, Any] | None) -> dict[str, Any] | None:
        """Keep the decision in receipts without duplicating the full catalog."""
        if not thought:
            return None
        return {
            "pressure_id": thought.get("pressure_id"),
            "pressure_receipt": thought.get("pressure_receipt"),
            "governing_pressure": thought.get("governing_pressure"),
            "intent": thought.get("intent"),
            "questions": thought.get("questions"),
            "constraints": thought.get("constraints"),
            "selected_machine": thought.get("selected_machine"),
            "production_goal": thought.get("production_goal"),
            "research_goal": thought.get("research_goal"),
            "repair_target": thought.get("repair_target"),
            "required_item": thought.get("required_item"),
            "curvature_tear": thought.get("curvature_tear"),
            "recipe_flow_plan": thought.get("recipe_flow_plan"),
            "catalog_tick": thought.get("catalog_tick"),
        }

    def _close(self, key: str, pending: Pending, observation: dict[str, Any]) -> None:
        final = observation.get("last_ferment") or {}
        if final.get("proposal_id") != pending.proposal_id:
            # A save may contain a later world receipt than the observer's local
            # open transaction (for example after restoring or upgrading the
            # mod).  The world reports no pending ghosts, so preserve the
            # mismatch as residue and release the observer lane; never strand
            # it forever and never invent a training reward.
            append_jsonl(RECEIPTS_PATH, {
                "schema": "fin-factory-observer-recovery-v0.1",
                "terminal_unit": pending.terminal_unit,
                "proposal_id": pending.proposal_id,
                "pressure_id": (pending.pressure_receipt or {}).get("pressure_id"),
                "pressure_receipt": pending.pressure_receipt,
                "observer_close": "WORLD_RECEIPT_NOT_RECOVERABLE",
                "world_last_ferment": final,
                "transaction": "CLOSED_WITHOUT_WEIGHT_UPDATE",
            })
            del self.pending[key]
            self._save_state()
            return
        candidate = pending.candidates[pending.selected_index]
        if final.get("decision") == "SEATED":
            self._queue_metabolic(
                pending.terminal_unit, pending.proposal_id, candidate,
                pending.candidates, pending.selected_index,
                F_before=pending.F_before,
                throughput_before=pending.throughput_before,
                seated_tick=int(observation.get("tick") or 0),
                world_close=final,
                pressure_receipt=pending.pressure_receipt,
                policy_trace=[EncodedTrajectory.from_json(row) for row in (pending.policy_trace or [])],
            )
            metabolic = (
                self.metabolic_pending.get(key)
                or (self.deferred_metabolic.get(key) or [{}])[-1]
            )
            metabolic["parent_world"] = pending.ledger["fingerprint"]
            metabolic["child_world"] = sort_world(observation)["fingerprint"]
            self._save_state()
        else:
            torch_update = self._train_world_refutation(
                pending.candidates, pending.selected_index,
                observation=pending.observation_before,
                thought={"pressure_receipt": pending.pressure_receipt},
                ledger=pending.ledger,
                policy_trace=pending.policy_trace,
            )
            ancestry = {
                "schema": "fin-move-ancestry-v0.1", "proposal_id": pending.proposal_id,
                "pressure_id": (pending.pressure_receipt or {}).get("pressure_id"),
                "pressure_receipt": pending.pressure_receipt,
                "candidate_id": candidate["candidate_id"], "move_type": pending.move_type,
                "action": candidate.get("blueprint") or {"unit_numbers": candidate.get("unit_numbers") or []},
                "parent_world": pending.ledger["fingerprint"],
                "child_world": sort_world(observation)["fingerprint"],
                "world_close": final, "metabolic_close": "NOT_ADMITTED_TO_SCORING",
                "seated": False,
            }
            append_jsonl(ANCESTRY_PATH, ancestry)
        append_jsonl(RECEIPTS_PATH, {
            "schema": "fin-factory-observer-close-v0.1", "stage_order": self.STAGE_ORDER,
            "terminal_unit": pending.terminal_unit, "proposal_id": pending.proposal_id,
            "pressure_id": (pending.pressure_receipt or {}).get("pressure_id"),
            "pressure_receipt": pending.pressure_receipt,
            "world_lane_before": pending.observation_before, "world_lane_after": observation,
            "move_type": pending.move_type, "world_close": final,
            "torch_update": (
                "DEFERRED_UNTIL_CURVATURE_AND_DEMAND_REALIZATION_ARE_OBSERVED"
                if final.get("decision") == "SEATED" else torch_update
            ),
            "observer_close": "WORLD_SEATED_METABOLISM_OPEN" if final.get("decision") == "SEATED" else "WORLD_PULLBACK_CARRIED",
            "action_trace": {
                "pressure_id": (pending.pressure_receipt or {}).get("pressure_id"),
                "selected_candidate_id": candidate["candidate_id"],
                "world_projection": final.get("decision"),
                "metabolic_close": "PENDING" if final.get("decision") == "SEATED" else "NEGATIVE_WORLD_REFUTATION",
            },
            "transaction": "METABOLISM_OPEN" if final.get("decision") == "SEATED" else "CLOSED",
        })
        del self.pending[key]
        self._save_state()

    def _resolve_metabolic(
        self,
        terminal: int,
        transition: dict[str, Any],
        sample: dict[str, Any],
    ) -> None:
        key = str(terminal)
        pending = self.metabolic_pending.get(key)
        if not pending or int(sample.get("tick") or 0) <= int(pending.get("seated_tick") or 0):
            return
        F_before = float(pending.get("F_before") or 0.0)
        comparison_hessian = pending.get("comparison_hessian") or self.curvature.matrix
        F_after = curvature_energy(list(sample["vector"]), comparison_hessian)
        throughput_before = float(pending.get("throughput_before") or 0.0)
        throughput_after = float(sample.get("credited_throughput") or 0.0)
        demand_before = float(pending.get("demand_satisfied_before") or 0.0)
        demand_after = float(sample.get("satisfied_demand_rate") or 0.0)
        delta_F = F_after - F_before
        throughput_delta = throughput_after - throughput_before
        demand_delta = demand_after - demand_before
        proposal_id = str(pending.get("proposal_id") or "")
        causal_progress = dict(self.proposal_progress.get(proposal_id) or {})
        causal_progress_weight = float(causal_progress.get("depth_weighted_crafts") or 0.0) + float(
            causal_progress.get("depth_weighted_material_gain") or 0.0
        )
        causal_progress_observed = causal_progress_weight > 1e-9
        throughput_floor_admitted = throughput_delta >= -1e-9
        demand_floor_admitted = demand_delta >= -1e-9
        world_seated = (pending.get("world_close") or {}).get("decision") == "SEATED"
        proposal_residues = [
            row for row in transition.get("residues") or []
            if str(row.get("owner_proposal_id") or "") == proposal_id
        ]
        # Residue and progress are independent facets. A miner which produced
        # ore and then clogged is not a total refutation; the successful
        # extraction component must survive while the clog remains pressure.
        realization_refuted = bool(proposal_residues) and not causal_progress_observed
        floor_admitted = world_seated and demand_floor_admitted and throughput_floor_admitted and not realization_refuted
        move_type = str(pending.get("move_type") or "BIRTH")
        is_yield = move_type == "YIELD"
        # YIELD authors no world delta. It can carry an ungrounded residue, but
        # it cannot claim curvature descent caused by the player or by an
        # already-running factory.
        causal_progress_reward = min(4.0, math.log1p(max(0.0, causal_progress_weight)))
        residue_debit = min(2.0, 0.25 * len(proposal_residues))
        metabolic_reward = 0.0 if is_yield else (
            max(-4.0, min(4.0, causal_progress_reward - max(0.0, delta_F) - residue_debit))
            if causal_progress_observed and world_seated
            else (-delta_F if floor_admitted else -max(0.25, abs(delta_F)))
        )
        loss_value = None
        cortex_update: dict[str, Any] | None = None
        certified_component_update: dict[str, Any] | None = None
        certified_component_candidate: dict[str, Any] | None = None
        metabolic_traces: list[EncodedTrajectory] = []
        if not is_yield:
            if pending.get("policy_trace"):
                metabolic_traces = [EncodedTrajectory.from_json(row) for row in pending["policy_trace"]]
            else:
                fallback_candidate = {
                    "candidate_id": pending.get("candidate_id"),
                    "move_type": pending.get("move_type") or "BIRTH",
                    "blueprint": pending.get("action") or {},
                }
                metabolic_traces = [self.model.codec.trajectory(
                    {}, {"pressure_receipt": pending.get("pressure_receipt")}, {}, fallback_candidate,
                )]
            selected_index = min(int(pending.get("selected_index") or 0), len(metabolic_traces) - 1)
            cortex_update = self.model.learn_trace(
                metabolic_traces, selected_index, metabolic_reward, self.optimizer,
            )
            component_cells = list(causal_progress.get("causal_cells") or [])
            if causal_progress_observed and len(component_cells) >= 2:
                component_blueprint = {
                    "name": "world-certified-causal-component",
                    "cells": component_cells,
                    "growth_intent": "RECOVER_CAUSAL_PROGRESS",
                    "recipe_flow_family": (pending.get("action") or {}).get("recipe_flow_family"),
                }
                certified_component_candidate = {
                    "candidate_id": digest(component_blueprint)[:24],
                    "move_type": "BIRTH",
                    "blueprint": component_blueprint,
                }
                certified_trace = self.model.codec.trajectory(
                    {}, {"pressure_receipt": pending.get("pressure_receipt")}, {},
                    certified_component_candidate,
                    label=1.0, source="WORLD_CERTIFIED_CAUSAL_COMPONENT",
                )
                certified_component_update = self.model.learn_certified_trace(
                    certified_trace, self.optimizer,
                )
                append_jsonl(CHECKPOINT_PATH.parent / "factorio-cortex-online-trajectories.jsonl", {
                    "schema": "fin-factorio-cortex-online-trajectory-v0.1",
                    "pressure_receipt": pending.get("pressure_receipt"),
                    "action": component_blueprint,
                    "candidate_id": certified_component_candidate["candidate_id"],
                    "reward": causal_progress_reward,
                    "world_close": pending.get("world_close"),
                    "metabolic_close": "WORLD_CERTIFIED_CAUSAL_COMPONENT",
                    "causal_progress": causal_progress,
                    "encoded": certified_trace.json(),
                })
            self.model.save_checkpoint(
                CHECKPOINT_PATH,
                optimizer=self.optimizer,
                lineage=self.continuation_lineage,
                metrics={
                    "last_metabolic_close": cortex_update,
                    "last_certified_causal_component": certified_component_update,
                },
            )
            loss_value = cortex_update["loss"]
            append_jsonl(CHECKPOINT_PATH.parent / "factorio-cortex-online-trajectories.jsonl", {
                "schema": "fin-factorio-cortex-online-trajectory-v0.1",
                "pressure_receipt": pending.get("pressure_receipt"),
                "action": pending.get("action"),
                "candidate_id": pending.get("candidate_id"),
                "reward": float(metabolic_reward),
                "world_close": pending.get("world_close"),
                "metabolic_close": "PENDING_RECEIPT_BELOW",
                "encoded": metabolic_traces[selected_index].json(),
            })
        collision = self.curvature.collide(list(sample["vector"]))
        self.curvature.save()
        metabolic_close = "SEATED_YIELD_CARRY" if is_yield else (
            ("SEATED_CAUSAL_PROGRESS_WITH_RESIDUE" if proposal_residues else "SEATED_CAUSAL_PROGRESS")
            if causal_progress_observed and world_seated else ("SEATED_DESCENT" if floor_admitted and delta_F <= 0 else (
            "SEATED_NON_DESCENT" if floor_admitted else (
                "PULLED_BACK_REALIZATION_REFUTED" if realization_refuted
                else "PULLED_BACK_DEMAND_OR_THROUGHPUT_FLOOR"
            )
        )))
        ancestry = {
            "schema": "fin-move-ancestry-v0.1",
            "proposal_id": pending["proposal_id"],
            "pressure_id": pending.get("pressure_id"),
            "pressure_receipt": pending.get("pressure_receipt"),
            "candidate_id": pending["candidate_id"],
            "move_type": pending["move_type"],
            "action": pending["action"],
            "parent_world": pending.get("parent_world"),
            "child_world": pending.get("child_world"),
            "world_close": pending["world_close"],
            "F_before": F_before,
            "F_at_seat": F_after,
            "credited_throughput_before": throughput_before,
            "credited_throughput_at_seat": throughput_after,
            "demand_satisfied_before": demand_before,
            "demand_satisfied_at_seat": demand_after,
            "causal_progress": causal_progress,
            "metabolic_close": metabolic_close,
            "seated": world_seated if is_yield else floor_admitted and delta_F <= 0,
        }
        append_jsonl(ANCESTRY_PATH, ancestry)
        parent = _parent_template(ancestry)
        if parent:
            known = {row["template_id"] for row in self.low_curvature_parents}
            if parent["template_id"] not in known:
                self.low_curvature_parents.append(parent)
                self.low_curvature_parents.sort(key=lambda row: (float(row["F_at_seat"]), row["template_id"]))
                self.low_curvature_parents = self.low_curvature_parents[:64]
        if certified_component_candidate is not None:
            component_ancestry = {
                "schema": "fin-move-ancestry-v0.1",
                "proposal_id": proposal_id + ":causal-component",
                "pressure_id": pending.get("pressure_id"),
                "candidate_id": certified_component_candidate["candidate_id"],
                "move_type": "BIRTH",
                "action": certified_component_candidate["blueprint"],
                "world_close": pending["world_close"],
                "F_before": F_before,
                "F_at_seat": F_after,
                "causal_progress": causal_progress,
                "metabolic_close": "SEATED_CAUSAL_COMPONENT",
                "seated": True,
            }
            append_jsonl(ANCESTRY_PATH, component_ancestry)
            component_parent = _parent_template(component_ancestry)
            if component_parent:
                component_parent["source"] = "RECOVERABLE_CAUSAL_COMPONENT"
                known = {row["template_id"] for row in self.low_curvature_parents}
                if component_parent["template_id"] not in known:
                    self.low_curvature_parents.append(component_parent)
                    self.low_curvature_parents.sort(key=lambda row: (float(row["F_at_seat"]), row["template_id"]))
                    self.low_curvature_parents = self.low_curvature_parents[:64]
        append_jsonl(RECEIPTS_PATH, {
            "schema": "fin-factorio-metabolic-close-v0.1",
            "terminal_unit": terminal,
            "proposal_id": pending["proposal_id"],
            "pressure_id": pending.get("pressure_id"),
            "pressure_receipt": pending.get("pressure_receipt"),
            "candidate_id": pending["candidate_id"],
            "move_type": pending["move_type"],
            "F_before": F_before, "F_after": F_after, "delta_F": delta_F,
            "credited_throughput_before": throughput_before,
            "credited_throughput_after": throughput_after,
            "credited_throughput_delta": throughput_delta,
            "demand_satisfied_before": demand_before,
            "demand_satisfied_after": demand_after,
            "demand_satisfied_delta": demand_delta,
            "demand_floor_admitted": demand_floor_admitted,
            "throughput_floor_admitted": throughput_floor_admitted,
            "world_seated": world_seated,
            "factorio_realization_refuted": realization_refuted,
            "proposal_residues": proposal_residues,
            "causal_progress": causal_progress,
            "causal_progress_observed": causal_progress_observed,
            "causal_progress_reward": causal_progress_reward,
            "collision_gate_admitted": floor_admitted,
            "reward": metabolic_reward,
            "reward_law": (
                "YIELD receives no causal credit; complete candidates descend curvature under demand/throughput floors; "
                "net-new proposal-owned material or products retain separate positive causal-component credit while unresolved facets remain residue"
            ),
            "tear": sample.get("tear"),
            "hessian_debauchery": collision,
            "torch_update": ({
                "loss": loss_value,
                "detail": cortex_update,
                "certified_causal_component": certified_component_update,
                "checkpoint": str(CHECKPOINT_PATH),
                "parent_recovery": self.model.recoverability_receipt(),
                "holonomy": self.model.holonomy_receipt(
                    metabolic_traces,
                    min(int(pending.get("selected_index") or 0), len(metabolic_traces) - 1),
                ),
            } if not is_yield else {
                "loss": None, "reason": "NO_UPDATE_UNATTRIBUTED_YIELD",
            }),
            "observer_close": metabolic_close,
            "action_trace": {
                "pressure_id": pending.get("pressure_id"),
                "selected_candidate_id": pending["candidate_id"],
                "world_projection": (pending.get("world_close") or {}).get("decision"),
                "metabolic_close": metabolic_close,
            },
            "transaction": "CLOSED",
            "ancestry": ancestry,
        })
        del self.metabolic_pending[key]
        self.proposal_progress.pop(proposal_id, None)
        self._save_state()

    def _seat_research_pressure(self, terminal: int, thought: dict[str, Any]) -> None:
        law = thought.get("factorio_law") or {}
        if (law.get("research") or {}).get("current"):
            return
        goal = thought.get("research_goal") or {}
        technology = goal.get("name") if goal.get("ready") and not goal.get("researched") else None
        if not technology:
            return
        try:
            result = self.client.start_research(terminal, str(technology))
        except RuntimeError as error:
            append_jsonl(RECEIPTS_PATH, {
                "schema": "fin-factorio-research-pullback-v0.1",
                "terminal_unit": terminal, "technology": technology,
                "reason": str(error), "transaction": "CLOSED_WITH_RESIDUE",
            })
            return
        self.growth.invalidate_catalog(terminal)
        append_jsonl(RECEIPTS_PATH, {
            "schema": "fin-factorio-research-select-v0.1",
            "terminal_unit": terminal, "technology": technology,
            "world_close": result, "transaction": "CLOSED",
        })

    def cycle(self) -> None:
        self._stage("CONNECT_WORLD")
        if not getattr(self, "_world_connected", False):
            connection = self.client.connect()
            self._world_connected = True
        else:
            connection = {"apertures": self.client.apertures()}
        for aperture in connection.get("apertures") or []:
            terminal = int(aperture["terminal_unit"])
            key = str(terminal)
            self._stage("OBSERVE_WORLD", terminal=terminal)
            observation = self.client.observe(terminal)
            self._reconcile_timebase(terminal, int(observation.get("tick") or 0))
            if self.array_runtime is not None:
                # Resident authority begins with exact Factorio facts.  The
                # legacy GrowthPlanner and ReasoningBoundary are ancestry tools,
                # not live authors of the dual-Qwen cell or its action.
                self._stage("READ_EXACT_FACTORIO_LAW", terminal=terminal)
                catalog = self.client.catalog(terminal)
                self._stage("ENCODE_TYPED_FACTORIO_FIELD", terminal=terminal)
                array_result = self.array_runtime.cycle_terminal(
                    terminal,
                    observation,
                    catalog,
                )
                resident_health = {
                    "schema": "fin-resident-array-health-face-v0.1",
                    "intent": "RESIDENT_DUAL_QWEN_WORLD_ARRAY",
                    "pressure_id": (array_result or {}).get("pressure_id"),
                    "array_result": array_result,
                }
                self._stage("WRITE_SEMANTIC_HEALTH", terminal=terminal)
                self._write_health(terminal, observation, resident_health)
                continue
            self.reasoning.inspect(terminal, observation)
            self._stage("DERIVE_CAUSAL_PRESSURE", terminal=terminal)
            thought = self.growth.think(terminal, observation)
            self._seat_research_pressure(terminal, thought)
            self._stage("TEMPORAL_CAUSAL_AUDIT", terminal=terminal)
            transition = self.causal.observe(terminal, observation, thought.get("factorio_law") or {})
            self.growth.ingest_causal_transition(terminal, transition)
            if transition:
                self._accumulate_proposal_progress(transition)
                recipe_plan = thought.get("recipe_flow_plan")
                active_metabolic = self.metabolic_pending.get(key) or {}
                active_roots = ((active_metabolic.get("pressure_receipt") or {}).get("root_demands"))
                if active_roots is not None:
                    recipe_plan = build_recipe_flow_plan(
                        thought.get("factorio_law") or {}, observation,
                        root_demands=active_roots,
                    )
                sample = self.metabolism.observe(
                    terminal, transition, self.curvature.matrix, recipe_plan,
                )
                self.reasoning.inspect_tear(terminal, observation, sample.get("tear"))
                self._resolve_metabolic(terminal, transition, sample)
                self._resolve_deferred_metabolic(
                    terminal, observation, transition, sample,
                )
            if key in self.pending:
                if int(observation.get("pending_structures") or 0) == 0:
                    self._stage("WORLD_CLOSE", terminal=terminal)
                    self._close(key, self.pending[key], observation)
            elif key not in self.metabolic_pending and int(observation.get("pending_structures") or 0) == 0:
                self._stage("GENERATE_2", terminal=terminal)
                self._open(terminal, observation, thought)
            self._stage("WRITE_SEMANTIC_HEALTH", terminal=terminal)
            self._write_health(terminal, observation, thought)
        self._stage("CYCLE_CLOSED")

    def run(self, stop_path: Path) -> None:
        while not stop_path.exists():
            try:
                self.cycle()
            except (ConnectionError, OSError, TimeoutError, RuntimeError, ValueError) as error:
                append_jsonl(RECEIPTS_PATH, {"schema": "fin-factory-error-v0.1", "error": str(error), "time": time.time()})
                # Do not spin on a dead transport or malformed world binding.
                # Pending operations are already durable and resume explicitly.
                break
            array = self.array_runtime
            if array and array.task_stop_reason():
                append_jsonl(RECEIPTS_PATH, {"schema": "fin-task-stop-v0.1", "reason": array.task_stop_reason(),
                                            "terminal_returns": array.last_terminal_returns, "time": time.time()})
                break
            if array and array.tasks and all(task["status"] != "ACTIVE" for task in array.tasks.values()):
                break  # Pending identities remain durable; suspension never keeps the observer spinning.
            if array and array.tasks and all(
                task["status"] != "ACTIVE" or array.task_actions.get(task["task_id"], 0) >= task["max_actions"]
                for task in array.tasks.values()
            ) and not array.native_pending:
                break
            time.sleep(self.interval)
