from __future__ import annotations

import math
from collections import defaultdict, deque
from typing import Any


EPSILON = 1e-9


def _expected_amount(row: dict[str, Any]) -> float:
    """Expected product amount using only values exported by Factorio."""
    if row.get("amount") is not None:
        amount = float(row.get("amount") or 0.0)
    elif row.get("amount_min") is not None or row.get("amount_max") is not None:
        amount = 0.5 * (
            float(row.get("amount_min") or 0.0)
            + float(row.get("amount_max") or 0.0)
        )
    else:
        amount = 1.0
    return amount * float(row.get("probability") if row.get("probability") is not None else 1.0)


def _item_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        row for row in rows or []
        if row.get("name") and str(row.get("type") or "item") in {"item", "fluid"}
    ]


def _enabled_recipes(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        row for row in catalog.get("recipes") or []
        if row.get("enabled") and "recycling" not in str(row.get("category") or "")
    ]


def frontier_demands(
    catalog: dict[str, Any],
    observation: dict[str, Any],
    infrastructure_stock: dict[str, int] | None = None,
) -> list[dict[str, Any]]:
    """Bounded R(t): current science plus the next infrastructure stock layer."""
    infrastructure_stock = infrastructure_stock or {}
    technologies = list(catalog.get("technologies") or [])
    research = catalog.get("research") or {}
    face = next((row for row in technologies if row.get("name") == research.get("current")), None)
    if face is None:
        face = next((row for row in technologies if row.get("ready") and not row.get("researched")), None)

    demands: dict[tuple[str, str], dict[str, Any]] = {}
    if face:
        research_seconds = max(1.0, float(face.get("research_unit_energy") or 1.0))
        for ingredient in face.get("science_ingredients") or []:
            if not ingredient.get("name"):
                continue
            name = str(ingredient["name"])
            rate = max(1.0 / 60.0, float(ingredient.get("amount") or 1.0) / research_seconds)
            demands[(name, "item")] = {
                "item": name,
                "type": "item",
                "rate": rate,
                "reason": "CURRENT_RESEARCH_FRONTIER",
                "technology": face.get("name"),
            }

    available = {
        str(row.get("name")): int(row.get("count") or 0)
        for row in observation.get("reservoir") or [] if row.get("name")
    }
    enabled_products = {
        str(product.get("name"))
        for recipe in _enabled_recipes(catalog)
        for product in recipe.get("products") or []
        if product.get("name")
    }
    for item, minimum in sorted(infrastructure_stock.items()):
        if item not in enabled_products:
            continue
        deficit = max(0, int(minimum) - available.get(item, 0))
        if deficit <= 0:
            continue
        key = (str(item), "item")
        rate = min(1.0, max(1.0 / 60.0, deficit / 60.0))
        current = demands.get(key)
        if current:
            current["rate"] = float(current["rate"]) + rate
            current["reason"] = "RESEARCH_AND_INFRASTRUCTURE_FRONTIER"
        else:
            demands[key] = {
                "item": str(item), "type": "item", "rate": rate,
                "reason": "INFRASTRUCTURE_STOCK_FRONTIER", "stock_deficit": deficit,
            }
    return sorted(demands.values(), key=lambda row: (str(row["reason"]), str(row["item"])))[:16]


def _machine_index(catalog: dict[str, Any], observation: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], dict[str, int], dict[str, int]]:
    faces = {
        str(row.get("entity_name")): row
        for row in catalog.get("placeables") or [] if row.get("entity_name")
    }
    available = {
        str(row.get("name")): int(row.get("count") or 0)
        for row in observation.get("reservoir") or [] if row.get("name")
    }
    present: dict[str, int] = defaultdict(int)
    for entity in observation.get("world_entities") or []:
        if entity.get("name"):
            present[str(entity["name"])] += 1
    return faces, available, dict(present)


def _choose_machine(
    category: str,
    faces: dict[str, dict[str, Any]],
    available: dict[str, int],
    present: dict[str, int],
) -> dict[str, Any] | None:
    candidates = [
        face for face in faces.values()
        if category in set(face.get("crafting_categories") or [])
        and str(face.get("entity_type") or "") in {"assembling-machine", "furnace", "rocket-silo"}
    ]
    candidates.sort(key=lambda face: (
        available.get(str(face.get("item_name") or face.get("entity_name")), 0) <= 0,
        present.get(str(face.get("entity_name")), 0) <= 0,
        -float(face.get("crafting_speed") or 1.0),
        str(face.get("entity_name") or ""),
    ))
    return candidates[0] if candidates else None


def _choose_drill(
    category: str | None,
    faces: dict[str, dict[str, Any]],
    available: dict[str, int],
    present: dict[str, int],
) -> dict[str, Any] | None:
    candidates = [
        face for face in faces.values()
        if face.get("entity_type") == "mining-drill"
        and (not category or not face.get("resource_categories") or category in set(face.get("resource_categories") or []))
    ]
    candidates.sort(key=lambda face: (
        available.get(str(face.get("item_name") or face.get("entity_name")), 0) <= 0,
        present.get(str(face.get("entity_name")), 0) <= 0,
        -float(face.get("mining_speed") or 0.5),
        str(face.get("entity_name") or ""),
    ))
    return candidates[0] if candidates else None


def _existing_recipe_capacity(
    catalog: dict[str, Any], observation: dict[str, Any], faces: dict[str, dict[str, Any]],
) -> tuple[dict[str, float], dict[str, int], dict[str, float]]:
    recipes = {str(row.get("name")): row for row in _enabled_recipes(catalog) if row.get("name")}
    output_capacity: dict[str, float] = defaultdict(float)
    machine_counts: dict[str, int] = defaultdict(int)
    recipe_capacity: dict[str, float] = defaultdict(float)
    for entity in observation.get("world_entities") or []:
        if str(entity.get("type") or "") == "mining-drill" and entity.get("source_resource"):
            face = faces.get(str(entity.get("name"))) or {}
            resource = next((
                row for row in catalog.get("resources") or []
                if str(row.get("name") or "") == str(entity.get("source_resource"))
            ), {})
            mining_time = max(EPSILON, float(resource.get("mining_time") or 1.0))
            output_capacity[str(entity["source_resource"])] += max(
                EPSILON, float(face.get("mining_speed") or 0.5)
            ) / mining_time
            continue
        recipe_name = entity.get("recipe")
        if not recipe_name or str(recipe_name) not in recipes:
            continue
        recipe = recipes[str(recipe_name)]
        face = faces.get(str(entity.get("name"))) or {}
        speed = max(EPSILON, float(face.get("crafting_speed") or 1.0))
        energy = max(EPSILON, float(recipe.get("energy") or 0.5))
        crafts_per_second = speed / energy
        machine_counts[str(recipe_name)] += 1
        recipe_capacity[str(recipe_name)] += crafts_per_second
        for product in _item_rows(recipe.get("products") or []):
            output_capacity[str(product["name"])] += crafts_per_second * _expected_amount(product)
    return dict(output_capacity), dict(machine_counts), dict(recipe_capacity)


def build_recipe_flow_plan(
    catalog: dict[str, Any],
    observation: dict[str, Any],
    *,
    root_demands: list[dict[str, Any]] | None = None,
    infrastructure_stock: dict[str, int] | None = None,
    maximum_expansions: int = 256,
) -> dict[str, Any]:
    """Expand R(t) backward into integer-sized recipe families.

    The graph is descriptive, not a layout template. Factorio recipes author
    legal transformations; machine counts are the integer argmin satisfying
    supply >= demand. Existing configured production and live deposits are the
    only recursion grounds.
    """
    roots = list(root_demands) if root_demands is not None else frontier_demands(
        catalog, observation, infrastructure_stock,
    )
    recipes = _enabled_recipes(catalog)
    producers: dict[tuple[str, str], list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    all_producers: dict[tuple[str, str], list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for recipe in catalog.get("recipes") or []:
        if "recycling" in str(recipe.get("category") or ""):
            continue
        for product in _item_rows(recipe.get("products") or []):
            if _expected_amount(product) > EPSILON:
                all_producers[(str(product["name"]), str(product.get("type") or "item"))].append((recipe, product))
    for recipe in recipes:
        for product in _item_rows(recipe.get("products") or []):
            if _expected_amount(product) > EPSILON:
                producers[(str(product["name"]), str(product.get("type") or "item"))].append((recipe, product))
    for rows in producers.values():
        rows.sort(key=lambda pair: (float(pair[0].get("energy") or 0.5) / _expected_amount(pair[1]), str(pair[0].get("name") or "")))

    faces, available, present = _machine_index(catalog, observation)
    existing_output, existing_counts, existing_recipe_crafts = _existing_recipe_capacity(catalog, observation, faces)
    resources = {str(row.get("name")): row for row in catalog.get("resources") or [] if row.get("name")}
    resource_sources: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any] | None]] = {}
    for law in catalog.get("resource_laws") or []:
        for product in _item_rows(law.get("products") or []):
            resource_sources[(str(product["name"]), str(product.get("type") or "item"))] = (
                law, resources.get(str(law.get("name") or "")),
            )
    # Backward-compatible carrier snapshots did not export resource prototypes.
    for name, local in resources.items():
        resource_sources.setdefault((name, "item"), (local, local))

    demand: dict[tuple[str, str], float] = defaultdict(float)
    reasons: dict[tuple[str, str], set[str]] = defaultdict(set)
    layer: dict[tuple[str, str], int] = defaultdict(int)
    queue: deque[tuple[str, str]] = deque()
    for root in roots[:16]:
        key = (str(root.get("item") or root.get("name") or ""), str(root.get("type") or "item"))
        if not key[0] or float(root.get("rate") or 0.0) <= EPSILON:
            continue
        demand[key] += float(root["rate"])
        reasons[key].add(str(root.get("reason") or "FRONTIER"))
        queue.append(key)

    processed: dict[tuple[str, str], float] = defaultdict(float)
    existing_consumed: dict[tuple[str, str], float] = defaultdict(float)
    families: dict[str, dict[str, Any]] = {}
    edges: dict[tuple[str, str, str], dict[str, Any]] = {}
    residues: list[dict[str, Any]] = []
    protected_recipes: set[str] = set()
    expansions = 0
    while queue and expansions < maximum_expansions:
        key = queue.popleft()
        requested = demand[key]
        delta = requested - processed[key]
        if delta <= EPSILON:
            continue
        processed[key] = requested
        expansions += 1
        name, carrier_type = key

        # Configured capacity is a lawful recursion base. It does not prove
        # the world realization works; the later Factorio gate owns that.
        existing_remaining = max(0.0, existing_output.get(name, 0.0) - existing_consumed[key])
        covered = min(delta, existing_remaining)
        existing_consumed[key] += covered
        if covered > EPSILON:
            protected_recipes.update(
                str(recipe.get("name")) for recipe, _product in producers.get(key, [])
                if existing_counts.get(str(recipe.get("name")), 0) > 0
            )
        unmet = max(0.0, delta - covered)
        if unmet <= EPSILON:
            continue

        resource_source = resource_sources.get(key)
        if resource_source is not None:
            resource_law, local_resource = resource_source
            resource_name = str(resource_law.get("name") or name)
            drill = _choose_drill(str(resource_law.get("category") or "") or None, faces, available, present)
            family_id = f"extract:{name}"
            mining_time = max(EPSILON, float(resource_law.get("mining_time") or 1.0))
            speed = max(EPSILON, float((drill or {}).get("mining_speed") or 0.5))
            product = next((
                row for row in _item_rows(resource_law.get("products") or [])
                if str(row.get("name")) == name and str(row.get("type") or "item") == carrier_type
            ), {"amount": 1.0})
            unit_rate = speed * _expected_amount(product) / mining_time
            count = int(math.ceil(unmet / unit_rate - EPSILON))
            current_count = sum(
                1 for entity in observation.get("world_entities") or []
                if str(entity.get("type") or "") == "mining-drill"
                and str(entity.get("source_resource") or "") == resource_name
            )
            family = families.setdefault(family_id, {
                "family_id": family_id, "kind": "EXTRACTION", "recipe": None,
                "category": resource_law.get("category"), "resource_name": resource_name,
                "output": name, "output_type": carrier_type,
                "required_output_rate": 0.0, "machine": (drill or {}).get("entity_name"),
                "machine_item": (drill or {}).get("item_name"), "unit_output_rate": unit_rate,
                "machine_count": 0, "current_machine_count": current_count,
                "ingredients": [], "products": [{"name": name, "type": "item", "amount": 1}],
                "layer": layer[key], "grounds": "FACTORIO_RESOURCE_PROTOTYPE",
                "resource_available": bool(local_resource and float(local_resource.get("amount") or 0.0) > 0.0),
            })
            family["required_output_rate"] += unmet
            family["machine_count"] = int(math.ceil(float(family["required_output_rate"]) / unit_rate - EPSILON))
            family["planned_output_capacity"] = family["machine_count"] * unit_rate
            family["idle_capacity"] = max(0.0, family["planned_output_capacity"] - family["required_output_rate"])
            family["additional_machine_count"] = family["machine_count"]
            family["target_machine_count"] = current_count + family["machine_count"]
            family["unmet_machine_count"] = family["machine_count"]
            if not local_resource or float(local_resource.get("amount") or 0.0) <= 0.0:
                residues.append({
                    "kind": "RESOURCE_NOT_AVAILABLE_IN_APERTURE", "item": name,
                    "resource": resource_name, "rate": unmet, "family_id": family_id,
                })
            elif drill is None:
                residues.append({"kind": "MACHINE_CAPABILITY_UNAVAILABLE", "item": name, "rate": unmet, "family_id": family_id, "category": "mining"})
            continue

        choices = producers.get(key) or []
        if not choices:
            locked = sorted(
                str(recipe.get("name")) for recipe, _product in all_producers.get(key, [])
                if not recipe.get("enabled")
            )
            residues.append({
                "kind": "RECIPE_LOCKED" if locked else "ENABLED_RECIPE_UNAVAILABLE",
                "item": name, "type": carrier_type,
                "rate": unmet, "reasons": sorted(reasons[key]),
                **({"locked_recipes": locked} if locked else {}),
            })
            continue
        recipe, product = choices[0]
        recipe_name = str(recipe.get("name"))
        product_amount = max(EPSILON, _expected_amount(product))
        craft_rate = unmet / product_amount
        category = str(recipe.get("category") or "crafting")
        machine = _choose_machine(category, faces, available, present)
        speed = max(EPSILON, float((machine or {}).get("crafting_speed") or 1.0))
        energy = max(EPSILON, float(recipe.get("energy") or 0.5))
        crafts_per_machine = speed / energy
        machine_count = int(math.ceil(craft_rate / crafts_per_machine - EPSILON))
        family_id = f"recipe:{recipe_name}"
        family = families.setdefault(family_id, {
            "family_id": family_id, "kind": "RECIPE", "recipe": recipe_name,
            "category": category, "output": name, "output_type": carrier_type,
            "required_output_rate": 0.0, "required_craft_rate": 0.0,
            "machine": (machine or {}).get("entity_name"),
            "machine_item": (machine or {}).get("item_name"),
            "unit_craft_rate": crafts_per_machine,
            "machine_count": 0, "current_machine_count": existing_counts.get(recipe_name, 0),
            "ingredients": _item_rows(recipe.get("ingredients") or []),
            "products": _item_rows(recipe.get("products") or []),
            "layer": layer[key], "grounds": "ENABLED_FACTORIO_RECIPE",
        })
        family["required_output_rate"] += unmet
        family["required_craft_rate"] += craft_rate
        family["machine_count"] = int(math.ceil(float(family["required_craft_rate"]) / crafts_per_machine - EPSILON))
        family["planned_output_capacity"] = family["machine_count"] * crafts_per_machine * product_amount
        family["idle_capacity"] = max(0.0, family["planned_output_capacity"] - family["required_output_rate"])
        family["additional_machine_count"] = family["machine_count"]
        family["target_machine_count"] = family["current_machine_count"] + family["machine_count"]
        family["unmet_machine_count"] = family["machine_count"]
        if machine is None:
            residues.append({
                "kind": "MACHINE_CAPABILITY_UNAVAILABLE", "item": name, "rate": unmet,
                "family_id": family_id, "category": category,
            })

        for ingredient in family["ingredients"]:
            ingredient_name = str(ingredient["name"])
            ingredient_type = str(ingredient.get("type") or "item")
            ingredient_rate = craft_rate * float(ingredient.get("amount") or 0.0)
            ingredient_key = (ingredient_name, ingredient_type)
            demand[ingredient_key] += ingredient_rate
            reasons[ingredient_key].add(f"INPUT_TO:{family_id}")
            layer[ingredient_key] = max(layer[ingredient_key], layer[key] + 1)
            edge_key = (ingredient_name, ingredient_type, family_id)
            edge = edges.setdefault(edge_key, {
                "item": ingredient_name, "type": ingredient_type,
                "carrier": "fluid" if ingredient_type == "fluid" else "material",
                "to_family": family_id, "required_rate": 0.0,
            })
            edge["required_rate"] += ingredient_rate
            queue.append(ingredient_key)

    if queue:
        residues.append({
            "kind": "RECIPE_ANCESTRY_BOUND_REACHED", "remaining_boundaries": len(queue),
            "maximum_expansions": maximum_expansions,
        })

    family_rows = sorted(families.values(), key=lambda row: (-int(row.get("layer") or 0), str(row["family_id"])))
    blocked_items = {
        str(row.get("item")) for row in residues
        if row.get("item") and row.get("kind") in {
            "RESOURCE_EXHAUSTED", "RESOURCE_NOT_AVAILABLE_IN_APERTURE",
            "MACHINE_CAPABILITY_UNAVAILABLE", "RECIPE_LOCKED",
            "ENABLED_RECIPE_UNAVAILABLE", "RECIPE_ANCESTRY_BOUND_REACHED",
        }
    }
    # Block only descendants of an ungrounded boundary. Independent frontier
    # modules remain generative while the residue is carried.
    for family in family_rows:
        ingredients = {str(row.get("name")) for row in family.get("ingredients") or [] if row.get("name")}
        grounded = bool(family.get("resource_available", True)) and not ingredients.intersection(blocked_items)
        family["ancestry_grounded"] = grounded
        if not grounded and family.get("output"):
            blocked_items.add(str(family["output"]))
    for family in family_rows:
        machine_item = str(family.get("machine_item") or family.get("machine") or "")
        family["available_machine_items"] = available.get(machine_item, 0)
        family["buildable_now"] = bool(
            family.get("machine") and int(family.get("unmet_machine_count") or 0) > 0
            and available.get(machine_item, 0) > 0
            and family.get("resource_available", True)
            and family.get("ancestry_grounded", True)
        )

    total_boundary_demand = sum(demand.values())
    total_existing_supply = sum(min(rate, existing_output.get(key[0], 0.0)) for key, rate in demand.items())
    frontier_total = sum(float(row.get("rate") or 0.0) for row in roots)
    frontier_satisfied = sum(
        min(float(row.get("rate") or 0.0), existing_output.get(str(row.get("item")), 0.0))
        for row in roots
    )
    unmet_boundary = sum(max(0.0, rate - existing_output.get(key[0], 0.0)) for key, rate in demand.items())
    planned_capacity = sum(float(row.get("planned_output_capacity") or 0.0) for row in family_rows)
    planned_required = sum(float(row.get("required_output_rate") or 0.0) for row in family_rows)
    integer_idle = max(0.0, planned_capacity - planned_required)
    unmeetable_rate = sum(float(row.get("rate") or 0.0) for row in residues if row.get("rate") is not None)
    edge_rows = sorted(edges.values(), key=lambda row: (str(row["to_family"]), str(row["item"])))
    module_count = len({str(root.get("technology") or root.get("reason") or "frontier") for root in roots})
    next_family = next((row for row in family_rows if row.get("buildable_now")), None)
    metrics = {
        "frontier_demand_rate": frontier_total,
        "boundary_demand_rate": total_boundary_demand,
        "satisfied_demand_rate": frontier_satisfied,
        "boundary_satisfied_rate": total_existing_supply,
        "unmet_demand_rate": unmet_boundary,
        "machine_unmet_ratio": min(1.0, unmet_boundary / max(EPSILON, total_boundary_demand)),
        "integer_idle_ratio": min(1.0, integer_idle / max(EPSILON, planned_capacity)),
        "unresolved_boundary_ratio": min(1.0, unmeetable_rate / max(EPSILON, total_boundary_demand)),
        "factory_unmet_ratio": min(1.0, (frontier_total - frontier_satisfied) / max(EPSILON, frontier_total)),
    }
    tears = []
    for row in residues:
        tears.append({
            **row, "axis": "module_residual", "invariant": "I_recover",
            "signed_residual": float(row.get("rate") or 1.0),
            "curvature": min(1.0, float(row.get("rate") or 1.0) / max(EPSILON, total_boundary_demand)),
        })
    for family in family_rows:
        if int(family.get("unmet_machine_count") or 0) > 0:
            tears.append({
                "kind": "FAMILY_CAPACITY_DEFICIT", "axis": "family_residual",
                "invariant": "I_cons(recipe)", "family_id": family["family_id"],
                "recipe": family.get("recipe"), "item": family.get("output"),
                "signed_residual": -float(family.get("required_output_rate") or 0.0),
                "curvature": min(1.0, float(family.get("required_output_rate") or 0.0) / max(EPSILON, total_boundary_demand)),
            })
    tears.sort(key=lambda row: (-float(row.get("curvature") or 0.0), str(row.get("kind") or ""), str(row.get("family_id") or row.get("item") or "")))

    return {
        "schema": "fin-recipe-flow-plan-v0.1",
        "law": "Factorio recipes define legal nodes; supply >= demand and integer idle is minimized",
        "root_demands": roots,
        "families": family_rows,
        "edges": edge_rows,
        "hierarchy": {
            "machines": sum(int(row.get("machine_count") or 0) for row in family_rows),
            "families": len(family_rows),
            "modules": module_count,
            "factory": 1 if roots else 0,
        },
        "metrics": metrics,
        "typed_residues": residues,
        "tears": tears,
        "next_family": next_family,
        "protected_recipes": sorted(protected_recipes),
        "requires_yield": bool(roots) and next_family is None and metrics["factory_unmet_ratio"] > EPSILON,
        "close_condition": "Factorio SEATED and demand satisfaction does not regress; equality is not required",
    }


def vector_with_recipe_flow(vector: list[float], plan: dict[str, Any] | None) -> list[float]:
    """Put the plan lane on the first four Hessian axes; retain world-time axes."""
    result = list(vector)
    if not plan or len(result) < 8:
        return result
    metrics = plan.get("metrics") or {}
    result[0] = float(metrics.get("machine_unmet_ratio") or 0.0)
    result[1] = float(metrics.get("integer_idle_ratio") or 0.0)
    result[2] = float(metrics.get("unresolved_boundary_ratio") or 0.0)
    result[3] = float(metrics.get("factory_unmet_ratio") or 0.0)
    return result


def demanded_recipes(plan: dict[str, Any] | None) -> set[str]:
    return set((plan or {}).get("protected_recipes") or []) | {
        str(row.get("recipe")) for row in (plan or {}).get("families") or []
        if row.get("recipe") and float(row.get("required_output_rate") or 0.0) > EPSILON
    }
