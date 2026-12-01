from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from .recipe_flow import build_recipe_flow_plan, frontier_demands


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "factorio_factory_v0_1"
THINKING_PATH = RUN_DIR / "growth-thinking.jsonl"
DEMONSTRATIONS_PATH = RUN_DIR / "player-blueprint-demonstrations-v0.2.json"


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(canonical(value) + "\n")


class DemonstrationLibrary:
    """Normalized player blueprints available to Generate_2 as ancestry."""

    def __init__(self, path: Path = DEMONSTRATIONS_PATH) -> None:
        self.path = path
        if path.exists():
            self.rows = json.loads(path.read_text(encoding="utf-8")).get("demonstrations") or {}
        else:
            self.rows: dict[str, dict[str, Any]] = {}

    def ingest(self, rows: list[dict[str, Any]]) -> int:
        added = 0
        for source in rows or []:
            cells = [
                {
                    "entity_name": str(cell.get("entity_name")),
                    "x": float(cell.get("x") or 0),
                    "y": float(cell.get("y") or 0),
                    "direction": int(cell.get("direction") or 0),
                    **({"recipe": str(cell["recipe"])} if cell.get("recipe") else {}),
                }
                for cell in source.get("cells") or []
                if cell.get("entity_name")
            ]
            if len(cells) < 2:
                continue
            identity = digest(cells)[:24]
            if identity in self.rows:
                continue
            self.rows[identity] = {
                "template_id": identity,
                "source": source.get("source") or "PLAYER_BLUEPRINT",
                "demonstration_id": source.get("demonstration_id"),
                "player_index": source.get("player_index"),
                "captured_tick": source.get("captured_tick"),
                "cells": cells,
            }
            added += 1
        if added:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps({
                "schema": "fin-player-blueprint-library-v0.1",
                "law": "demonstrations are reusable ancestry, not universal law",
                "demonstrations": self.rows,
            }, indent=2) + "\n", encoding="utf-8")
        return added

    def ingest_observation(self, observation: dict[str, Any]) -> int:
        """Recover only unowned/player structure as copyable ancestry.

        The prior collector deliberately ignored authorship. Once Fin began
        running continuously, that made its own failed columns look like fresh
        player demonstrations and recursively amplified them. `authored_units`
        is the world witness separating generated descendants from the
        independent examples supplied by the player.
        """
        by_unit = {
            int(row["unit_number"]): row
            for row in observation.get("world_entities") or []
            if row.get("unit_number") is not None
        }
        fin_owned = {
            int(unit) for unit, metadata in (observation.get("authored_units") or {}).items()
            if (metadata or {}).get("proposal_id")
        }
        rows: list[dict[str, Any]] = []
        machine_types = {"mining-drill", "furnace", "assembling-machine", "lab"}
        for structure in observation.get("structures") or []:
            members = [
                by_unit[int(unit)] for unit in structure.get("member_units") or []
                if int(unit) in by_unit and int(unit) not in fin_owned
            ]
            for machine in (row for row in members if row.get("type") in machine_types):
                mx, my = float(machine["position"]["x"]), float(machine["position"]["y"])
                local = sorted(
                    (row for row in members if abs(float(row["position"]["x"]) - mx) + abs(float(row["position"]["y"]) - my) <= 6),
                    key=lambda row: (
                        abs(float(row["position"]["x"]) - mx) + abs(float(row["position"]["y"]) - my),
                        int(row["unit_number"]),
                    ),
                )[:16]
                if len(local) < 2:
                    continue
                min_x = min(float(row["position"]["x"]) for row in local)
                min_y = min(float(row["position"]["y"]) for row in local)
                rows.append({
                    "source": "VERIFIED_PLAYER_FACTORY_ANCESTRY",
                    "demonstration_id": f"structure:{structure.get('structure_id')}:{machine.get('unit_number')}",
                    "captured_tick": observation.get("tick"),
                    "cells": [{
                        "entity_name": row["name"],
                        "x": float(row["position"]["x"]) - min_x,
                        "y": float(row["position"]["y"]) - min_y,
                        "direction": int(row.get("direction") or 0),
                        **({"recipe": row["recipe"]} if row.get("recipe") else {}),
                    } for row in local],
                })
        return self.ingest(rows)

    def templates(self) -> list[dict[str, Any]]:
        return [self.rows[key] for key in sorted(self.rows)]


class GrowthPlanner:
    """Resident Expand/Select pressure over Factorio's exported law graph."""

    def __init__(
        self,
        client: Any,
        *,
        thinking_path: Path = THINKING_PATH,
        demonstrations_path: Path = DEMONSTRATIONS_PATH,
    ) -> None:
        self.client = client
        self.thinking_path = thinking_path
        self.library = DemonstrationLibrary(demonstrations_path)
        self._catalog_cache: dict[int, tuple[float, dict[str, Any]]] = {}
        self._last_thought: dict[int, str] = {}
        self._causal_residue: dict[int, list[dict[str, Any]]] = {}
        self._curvature_tear: dict[int, dict[str, Any] | None] = {}

    def ingest_causal_transition(self, terminal: int, transition: dict[str, Any] | None) -> None:
        if transition is not None:
            self._causal_residue[terminal] = list(transition.get("residues") or [])
            self._curvature_tear[terminal] = transition.get("tear")

    def _catalog(self, terminal: int) -> dict[str, Any]:
        cached = self._catalog_cache.get(terminal)
        if cached and time.monotonic() - cached[0] < 10.0:
            return cached[1]
        result = self.client.catalog(terminal)
        self._catalog_cache[terminal] = (time.monotonic(), result)
        return result

    def invalidate_catalog(self, terminal: int) -> None:
        self._catalog_cache.pop(terminal, None)

    def _enrich_catalog(self, terminal: int, law: dict[str, Any], names: list[str]) -> dict[str, Any]:
        """Recover recipe ancestry hidden behind the carrier's bounded snapshot."""
        try:
            supplement = self.client.catalog(terminal, sorted(set(names))[:64])
        except TypeError:
            # Small test/domain clients may expose only the original one-arg boundary.
            return law
        merged = dict(law)
        identities = {
            "placeables": lambda row: str(row.get("entity_name") or row.get("item_name") or ""),
            "recipes": lambda row: str(row.get("name") or ""),
            "technologies": lambda row: str(row.get("name") or ""),
            "resources": lambda row: str(row.get("name") or ""),
            "resource_laws": lambda row: str(row.get("name") or ""),
        }
        for key, identity in identities.items():
            rows = {identity(row): row for row in law.get(key) or [] if identity(row)}
            rows.update({identity(row): row for row in supplement.get(key) or [] if identity(row)})
            merged[key] = [rows[name] for name in sorted(rows)]
        if supplement.get("research"):
            merged["research"] = supplement["research"]
        merged["tick"] = max(int(law.get("tick") or 0), int(supplement.get("tick") or 0))
        self._catalog_cache[terminal] = (time.monotonic(), merged)
        return merged

    @staticmethod
    def _present(observation: dict[str, Any]) -> set[str]:
        return {str(row.get("name")) for row in observation.get("world_entities") or [] if row.get("name")}

    @staticmethod
    def _available(observation: dict[str, Any]) -> dict[str, int]:
        return {
            str(row.get("name")): int(row.get("count") or 0)
            for row in observation.get("reservoir") or [] if row.get("name")
        }

    @staticmethod
    def _world_items(observation: dict[str, Any]) -> dict[str, float]:
        result: dict[str, float] = {}
        for row in observation.get("reservoir") or []:
            if row.get("name"):
                result[str(row["name"])] = result.get(str(row["name"]), 0.0) + float(row.get("count") or 0.0)
        for entity in observation.get("world_entities") or []:
            for row in entity.get("inventories") or []:
                if row.get("name"):
                    result[str(row["name"])] = result.get(str(row["name"]), 0.0) + float(row.get("count") or 0.0)
            for line in entity.get("transport_lines") or []:
                for row in line.get("contents") or []:
                    if row.get("name"):
                        result[str(row["name"])] = result.get(str(row["name"]), 0.0) + float(row.get("count") or 0.0)
        return result

    def think(self, terminal: int, observation: dict[str, Any]) -> dict[str, Any]:
        self.library.ingest(observation.get("player_demonstrations") or [])
        self.library.ingest_observation(observation)
        law = self._catalog(terminal)
        available = self._available(observation)
        world_items = self._world_items(observation)
        structures = observation.get("structures") or []
        placeables = {row.get("entity_name"): row for row in law.get("placeables") or []}
        enabled_recipes = [
            row for row in law.get("recipes") or []
            if row.get("enabled") and "recycling" not in str(row.get("category") or "")
        ]
        causal_residue = list(self._causal_residue.get(terminal) or [])
        curvature_tear = self._curvature_tear.get(terminal)
        # Infrastructure preference is learned from typed trajectories.  A
        # hand-authored belt/inserter/pole/chest stock floor made belts the
        # governing pressure before the world had supplied that consequence.
        # The recipe graph remains observable, but it no longer authors a
        # material curriculum for the cortex.
        growth_material_stock: dict[str, int] = {}
        production_goal = None
        missing_item = None
        research = law.get("research") or {}
        technologies = list(law.get("technologies") or [])
        frontier = [row for row in technologies if row.get("ready") and not row.get("researched")]
        research_face = next((row for row in technologies if row.get("name") == research.get("current")), None)
        research_face = research_face or (frontier[0] if frontier else None)
        science_item = next((
            row.get("name") for row in (research_face or {}).get("science_ingredients") or [] if row.get("name")
        ), None)
        if science_item:
            production_goal = next((
                row for row in enabled_recipes
                if any(product.get("name") == science_item for product in row.get("products") or [])
            ), None)

        # A time-observed obstruction outranks the construction-stock heuristic.
        # This does not author a layout: it pulls the live recipe relation back
        # to the first missing input and asks Generate_2 for a new candidate.
        repair_candidates = [
            row for row in causal_residue
            if row.get("kind") in {"RECIPE_INPUT_ABSENT", "RECIPE_INPUT_NOT_OBSERVED", "FLUID_INPUT_ABSENT"}
            and row.get("recipe") and row.get("missing_inputs")
        ]
        repair_candidates.sort(key=lambda row: (
            row.get("owner_proposal_id") is None,
            str(row.get("recipe") or ""),
            int(row.get("unit_number") or 0),
        ))
        repair = repair_candidates[0] if repair_candidates else None
        if repair:
            missing = [str(name) for name in repair.get("missing_inputs") or []]
            missing.sort(key=lambda name: (world_items.get(name, 0.0) > 0, name))
            missing_item = missing[0] if missing else None
            upstream = next((
                row for row in enabled_recipes
                if any(product.get("name") == missing_item for product in row.get("products") or [])
            ), None)
            if missing_item and world_items.get(missing_item, 0.0) > 0:
                production_goal = None
            elif upstream:
                production_goal = upstream

        # Expand the bounded frontier through Factorio's live recipe graph.
        # A stalled machine contributes a local demand boundary; the recursive
        # plan, rather than a one-hop inventory check, decides which upstream
        # family must exist next.
        recipe_roots = frontier_demands(law, observation, growth_material_stock)
        if missing_item:
            existing_root = next((row for row in recipe_roots if row.get("item") == missing_item), None)
            if existing_root:
                existing_root["rate"] = float(existing_root.get("rate") or 0.0) + 1.0
                existing_root["reason"] = "CAUSAL_REPAIR_AND_FRONTIER"
            else:
                recipe_roots.append({
                    "item": missing_item, "type": "item", "rate": 1.0,
                    "reason": "CAUSAL_RECIPE_INPUT_PRESSURE",
                    "target_unit": (repair or {}).get("unit_number"),
                    "target_recipe": (repair or {}).get("recipe"),
                })
        recipe_flow_plan = build_recipe_flow_plan(
            law, observation, root_demands=recipe_roots,
            infrastructure_stock=growth_material_stock,
        )
        # A missing producer may mean "outside the 256-row snapshot", not
        # "absent from Factorio". Pull the named boundary through the catalog
        # interface, then rerun the same recursion. A returned disabled recipe
        # becomes RECIPE_LOCKED; only a genuinely absent producer remains
        # ENABLED_RECIPE_UNAVAILABLE.
        for _ in range(4):
            unresolved_names = [
                str(row.get("item")) for row in recipe_flow_plan.get("typed_residues") or []
                if row.get("kind") == "ENABLED_RECIPE_UNAVAILABLE" and row.get("item")
            ]
            if not unresolved_names:
                break
            recipe_count = len(law.get("recipes") or [])
            law = self._enrich_catalog(terminal, law, unresolved_names)
            if len(law.get("recipes") or []) == recipe_count:
                break
            recipe_flow_plan = build_recipe_flow_plan(
                law, observation, root_demands=recipe_roots,
                infrastructure_stock=growth_material_stock,
            )
        placeables = {row.get("entity_name"): row for row in law.get("placeables") or []}
        enabled_recipes = [
            row for row in law.get("recipes") or []
            if row.get("enabled") and "recycling" not in str(row.get("category") or "")
        ]
        next_family = recipe_flow_plan.get("next_family") or {}
        planned_recipe_name = next_family.get("recipe")
        if planned_recipe_name:
            production_goal = next((row for row in enabled_recipes if row.get("name") == planned_recipe_name), production_goal)

        producer_machine = str(next_family.get("machine") or "") or None
        selected_machine = producer_machine
        if recipe_flow_plan.get("requires_yield"):
            intent = "CARRY_UNMEETABLE_DEMAND"
        elif next_family.get("kind") == "EXTRACTION":
            intent = "ESTABLISH_EXTRACTION"
        elif repair and production_goal:
            intent = "ESTABLISH_UPSTREAM_PRODUCTION"
        elif repair:
            intent = "SUPPLY_RECIPE_INPUT"
        elif not structures:
            intent = "NUCLEATE_CONNECTED_FACTORY"
        # Missing construction quanta are an upstream dependency of bridge
        # work.  Generate_2 must first grow their lawful recipe chain; component
        # count alone must not monopolize the selection surface.
        elif production_goal and producer_machine:
            intent = "ESTABLISH_MATERIAL_PRODUCTION"
        elif len(structures) > 1:
            intent = "CONNECT_COMPONENTS"
        elif self.library.templates():
            intent = "COPY_AND_VARY_PLAYER_ANCESTRY"
        else:
            intent = "EXTEND_CONNECTED_FACTORY"

        recipe_times = [{
            "name": row.get("name"), "seconds": row.get("energy"),
            "ingredients": row.get("ingredients"), "products": row.get("products"),
        } for row in enabled_recipes[:64]]
        resource_origins = [{
            "name": row.get("name"), "amount": row.get("amount"),
            "entity_count": row.get("entity_count"), "samples": (row.get("samples") or [])[:4],
        } for row in law.get("resources") or []]
        thought = {
            "schema": "fin-growth-thought-v0.1",
            "tick": observation.get("tick"),
            "generation": observation.get("generation"),
            "terminal_unit": terminal,
            "governing_pressure": "THE FACTORY MUST GROW",
            "intent": intent,
            "questions": {
                "what_buildings_should_i_place": {
                    "next_missing_capability": None,
                    "selected_machine": selected_machine,
                    "production_goal": ({
                        "recipe": production_goal.get("name"),
                        "category": production_goal.get("category"),
                        "ingredients": production_goal.get("ingredients"),
                        "products": production_goal.get("products"),
                        "seconds": production_goal.get("energy"),
                    } if production_goal else None),
                    "available_placeable_items": sorted(name for name, count in available.items() if count > 0 and name in placeables),
                },
                "how_do_they_connect": {
                    "interaction_components": len(structures),
                    "rule": "recipe outputs satisfy typed downstream input boundaries; geometry only realizes that causal graph",
                    "recipe_flow_edges": recipe_flow_plan.get("edges"),
                },
                "should_i_copy_existing_buildings": {
                    "player_demonstrations_available": len(self.library.templates()),
                    "answer": bool(self.library.templates()),
                    "use": "relevant examples compete inside the active recipe-family surface",
                },
                "where_do_resources_come_from": resource_origins,
                "how_much_time_does_stuff_take": {
                    "recipes": recipe_times,
                    "research": law.get("research"),
                    "research_frontier": [row for row in law.get("technologies") or [] if row.get("ready")][:32],
                },
            },
            "constraints": {
                "all_factory_entities_interconnected": True,
                "simultaneous_production_required": False,
                "lane_clog_allowed": True,
                "materials_are_factorio_inventory": True,
                "recipes_are_force_research_state": True,
                "growth_material_stock": growth_material_stock,
            },
            "selected_machine": selected_machine,
            "production_goal": production_goal,
            "recipe_flow_plan": recipe_flow_plan,
            "research_goal": research_face,
            "causal_residue": causal_residue[:32],
            "curvature_tear": curvature_tear,
            "repair_target": repair,
            "required_item": missing_item,
            "tear_unit": (curvature_tear or {}).get("unit_number"),
            "tear_kind": (curvature_tear or {}).get("kind"),
            "world_item_counts": world_items,
            "available_inventory": available,
            "catalog_tick": law.get("tick"),
        }
        pressure_body = {
            "schema": "fin-causal-pressure-v0.1",
            "terminal_unit": terminal,
            "generation": thought["generation"],
            "governing_pressure": thought["governing_pressure"],
            "intent": intent,
            "root_demands": recipe_flow_plan.get("root_demands"),
            "recipe_flow_digest": digest(recipe_flow_plan),
            "recipe_flow_metrics": recipe_flow_plan.get("metrics"),
            "next_family": next_family or None,
            "typed_residues": recipe_flow_plan.get("typed_residues"),
            "repair": {
                "unit_number": (repair or {}).get("unit_number"),
                "kind": (repair or {}).get("kind"),
                "required_item": missing_item,
            },
            "curvature_tear": {
                "unit_number": (curvature_tear or {}).get("unit_number"),
                "kind": (curvature_tear or {}).get("kind"),
            },
            "research": law.get("research"),
        }
        pressure_id = digest(pressure_body)
        thought["pressure_id"] = pressure_id
        thought["pressure_receipt"] = {**pressure_body, "pressure_id": pressure_id}
        signature = pressure_id
        if self._last_thought.get(terminal) != signature:
            append_jsonl(self.thinking_path, thought)
            self._last_thought[terminal] = signature
        thought["factorio_law"] = law
        return thought
