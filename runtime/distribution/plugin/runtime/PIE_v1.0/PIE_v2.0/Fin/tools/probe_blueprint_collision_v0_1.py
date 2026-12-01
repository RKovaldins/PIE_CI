from __future__ import annotations

"""Recover the exact Factorio-side collision facets of the latest failed birth."""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any


FIN_ROOT = Path(__file__).resolve().parents[1]
if str(FIN_ROOT / "factorio_bridge") not in sys.path:
    sys.path.insert(0, str(FIN_ROOT / "factorio_bridge"))

from fin_factorio import Rcon  # noqa: E402


DEFAULT_ANCESTRY = FIN_ROOT / "runs" / "factorio_factory_v0_1" / "blueprint-ancestry.jsonl"
DEFAULT_OUTPUT = FIN_ROOT / "runs" / "factorio_factory_v0_1" / "collision-probe-latest.json"
DEFAULT_SECRET = FIN_ROOT / "factorio" / "runtime" / "fin-rcon.secret"


def _last_lines(path: Path, limit: int = 256, block_size: int = 65536) -> list[str]:
    """Read a bounded suffix without loading the multi-hundred-MB lineage."""
    with path.open("rb") as handle:
        handle.seek(0, 2)
        position = handle.tell()
        chunks: list[bytes] = []
        newline_count = 0
        while position > 0 and newline_count <= limit:
            width = min(block_size, position)
            position -= width
            handle.seek(position)
            chunk = handle.read(width)
            chunks.append(chunk)
            newline_count += chunk.count(b"\n")
    return b"".join(reversed(chunks)).decode("utf-8").splitlines()[-limit:]


def latest_collision(path: Path) -> dict[str, Any]:
    for line in reversed(_last_lines(path)):
        row = json.loads(line)
        reason = str(((row.get("world_close") or {}).get("reason") or ""))
        if row.get("move_type") == "BIRTH" and "conflicts with current world" in reason:
            return row
    raise RuntimeError("no recent Factorio blueprint-collision pullback found")


def lua_probe(cells: list[dict[str, Any]], surface_name: str = "nauvis") -> str:
    payload = json.dumps(cells, separators=(",", ":"), ensure_ascii=True)
    lua_string = json.dumps(payload)
    surface_string = json.dumps(surface_name)
    return (
        "/sc local cells=helpers.json_to_table(" + lua_string + ") "
        "local s=game.surfaces[" + surface_string + "] local f=game.forces.player local out={} "
        "for i,c in ipairs(cells) do local near={} "
        "for _,e in pairs(s.find_entities_filtered{position=c.position,radius=3}) do "
        "if #near<32 then near[#near+1]={name=e.name,type=e.type,position=e.position,force=e.force and e.force.name or nil} end end "
        "local base={name=c.entity_name,position=c.position,direction=c.direction or 0,force=f} "
        "out[i]={index=i,cell=c,tile=s.get_tile(c.position).name,"
        "normal=s.can_place_entity(base),"
        "manual_ghost=s.can_place_entity{name=c.entity_name,position=c.position,direction=c.direction or 0,force=f,build_check_type=defines.build_check_type.manual_ghost,forced=true},"
        "blueprint_ghost=s.can_place_entity{name=c.entity_name,position=c.position,direction=c.direction or 0,force=f,build_check_type=defines.build_check_type.blueprint_ghost,forced=true},"
        "nearby=near} end rcon.print(helpers.table_to_json(out))"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ancestry", type=Path, default=DEFAULT_ANCESTRY)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=27411)
    parser.add_argument("--password", default=os.environ.get("FIN_RCON_PASSWORD"))
    args = parser.parse_args()
    password = args.password
    if not password and DEFAULT_SECRET.is_file():
        password = DEFAULT_SECRET.read_text(encoding="utf-8").strip()
    if not password:
        parser.error("supply --password or FIN_RCON_PASSWORD")

    source = latest_collision(args.ancestry)
    cells = list(((source.get("action") or {}).get("cells") or []))
    if not cells:
        raise RuntimeError("latest collision lineage has no blueprint cells")
    with Rcon(args.host, args.port, password, timeout=30) as rcon:
        result = json.loads(rcon.command(lua_probe(cells)))
    receipt = {
        "schema": "fin-factorio-blueprint-collision-probe-v0.1",
        "proposal_id": source.get("proposal_id"),
        "candidate_id": source.get("candidate_id"),
        "world_reason": (source.get("world_close") or {}).get("reason"),
        "facets": result,
        "summary": {
            "cells": len(result),
            "normal_admitted": sum(bool(row.get("normal")) for row in result),
            "manual_ghost_admitted": sum(bool(row.get("manual_ghost")) for row in result),
            "blueprint_ghost_admitted": sum(bool(row.get("blueprint_ghost")) for row in result),
        },
        "authority": "read-only Factorio LuaSurface.can_place_entity collision oracle",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
