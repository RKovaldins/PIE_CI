from __future__ import annotations

"""Read-only live check: ask the trained cortex for Factorio blueprints."""

import argparse
import json
import sys
from pathlib import Path

import torch


FIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FIN))
sys.path.insert(0, str(FIN / "factorio_bridge"))

from factorio_factory.factorio_cortex import FactorioCortex
from factorio_factory.factory import SUPPORTED, _semantic_relation, audit_blueprint, sort_world
from factorio_factory.growth import GrowthPlanner
from fin_factorio import FinClient, Rcon


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--attempts", type=int, default=4)
    parser.add_argument("--port", type=int, default=27411)
    parser.add_argument("--checkpoint", type=Path, default=FIN / "runs" / "factorio_factory_v0_1" / "factorio-cortex.pt")
    parser.add_argument(
        "--status-only", action="store_true",
        help="Read the live world/catalog without loading or sampling the cortex.",
    )
    args = parser.parse_args()
    password = (FIN / "factorio" / "runtime" / "fin-rcon.secret").read_text(encoding="utf-8").strip()
    with Rcon("127.0.0.1", args.port, password, timeout=10) as rcon:
        client = FinClient(rcon)
        apertures = client.connect().get("apertures") or []
        if not apertures:
            raise RuntimeError("no live Fin aperture")
        terminal = int(apertures[0]["terminal_unit"])
        observation = client.observe(terminal)
        planner = GrowthPlanner(client)
        thought = planner.think(terminal, observation)
        if args.status_only:
            law = thought.get("factorio_law") or {}
            authored = observation.get("authored_units") or {}
            world_by_unit = {
                str(row.get("unit_number")): row
                for row in observation.get("world_entities") or []
                if row.get("unit_number") is not None
            }
            live_authored = []
            missing_authored = []
            for unit, ownership in authored.items():
                row = world_by_unit.get(str(unit))
                target = {
                    "unit_number": int(unit),
                    "proposal_id": (ownership or {}).get("proposal_id"),
                    "blueprint_name": (ownership or {}).get("blueprint_name"),
                }
                if row:
                    target.update({
                        "name": row.get("name"), "position": row.get("position"),
                        "recipe": row.get("recipe"), "source_resource": row.get("source_resource"),
                        "status": row.get("status_name"),
                    })
                    live_authored.append(target)
                else:
                    missing_authored.append(target)
            resources = [{
                "name": row.get("name"), "amount": row.get("amount"),
                "products": row.get("products"), "samples": (row.get("samples") or [])[:2],
            } for row in law.get("resources") or []]
            resource_laws = [{
                "name": row.get("name"), "category": row.get("category"),
                "products": row.get("products"),
            } for row in law.get("resource_laws") or [] if row.get("name") in {
                str(resource.get("name")) for resource in law.get("resources") or []
            }]
            print(json.dumps({
                "terminal": terminal,
                "tick": observation.get("tick"),
                "generation": observation.get("generation"),
                "entity_count": observation.get("entity_count"),
                "structure_count": len(observation.get("structures") or []),
                "pending_structures": observation.get("pending_structures"),
                "last_ferment": observation.get("last_ferment"),
                "reservoir": observation.get("reservoir") or [],
                "live_authored_count": len(live_authored),
                "missing_authored_count": len(missing_authored),
                "live_authored": live_authored,
                "missing_authored": missing_authored,
                "resources": resources,
                "resource_laws_for_local_resources": resource_laws,
                "intent": thought.get("intent"),
                "recipe_flow_plan": thought.get("recipe_flow_plan"),
            }, indent=2))
            return
        model = FactorioCortex(seed=11).to(torch.device("cuda" if torch.cuda.is_available() else "cpu"))
        model.load_checkpoint(args.checkpoint)
        model.eval()
        ledger = sort_world(observation)
        supported = set(SUPPORTED)
        geometry = {name: (1.0, 1.0) for name in SUPPORTED}
        prototype_types = {}
        for row in (thought.get("factorio_law") or {}).get("placeables") or []:
            name = str(row.get("entity_name") or "")
            if not name:
                continue
            supported.add(name)
            geometry[name] = (float(row.get("tile_width") or 1), float(row.get("tile_height") or 1))
            if row.get("entity_type"):
                prototype_types[name] = str(row["entity_type"])
        candidates, receipt = model.generate_candidates(
            observation, thought, ledger,
            lambda blueprint: audit_blueprint(blueprint, ledger, supported, geometry, prototype_types),
            local_relation=lambda left, right: bool(_semantic_relation(
                left, right, geometry=geometry, prototype_types=prototype_types,
            )),
            experiences=planner.library.templates(),
            attempts=args.attempts,
            seed=11,
        )
        print(json.dumps({
            "terminal": terminal,
            "generation": observation.get("generation"),
            "intent": thought.get("intent"),
            "next_family": (thought.get("recipe_flow_plan") or {}).get("next_family"),
            "resources": (thought.get("factorio_law") or {}).get("resources") or [],
            "model": model.recoverability_receipt(),
            "generation_receipt": receipt,
            "candidates": candidates,
        }, indent=2))


if __name__ == "__main__":
    main()
