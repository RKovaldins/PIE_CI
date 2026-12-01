from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "factorio_bridge"))

from fin_factorio import FinClient, Rcon  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    # A pristine headless save may generate its first spawn chunk during the
    # seeding command, so the integration probe deliberately allows that work.
    with Rcon("127.0.0.1", args.port, args.password, timeout=60) as rcon:
        raw = rcon.command(
            "/silent-command local ok,result=pcall(function() local s=game.surfaces[1]; "
            "for _,x in pairs(s.find_entities_filtered{name='fin-aperture-terminal'}) do x.destroy() end; "
            "local e=s.create_entity{name='fin-aperture-terminal',position={0.5,0.5},force='player',raise_built=true}; "
            "if not e then error('terminal creation failed') end; "
            "e.get_inventory(defines.inventory.chest).insert{name='transport-belt',count=16}; "
            "return e.unit_number end); rcon.print(helpers.table_to_json{ok=ok,result=tostring(result)})"
        )
        seeded = json.loads(raw)
        if not seeded["ok"]:
            raise RuntimeError(seeded["result"])
        unit = int(seeded["result"])
        client = FinClient(rcon, session="0123456789abcdef0123456789abcdef")
        connected = client.connect()
        assert any(row["terminal_unit"] == unit for row in connected["apertures"])
        before = client.observe(unit)
        cat = client.cat(unit)
        place = next((action for action in cat["actions"] if action["kind"] == "PLACE"), None)
        if place is None:
            raise AssertionError(json.dumps({"observation": before, "cat": cat}, indent=2))
        close = client.propose(unit, cat["generation"], place["action_id"], "factorio-smoke-v0-1")
        assert close["admitted"] is True, close
        after = client.observe(unit)
        assert after["entity_count"] == before["entity_count"] + 1, (before, after)
        print(json.dumps({
            "protocol": "fin-factorio-smoke-v0.1",
            "terminal_unit": unit,
            "cat_face_count": len(cat["actions"]),
            "selected_action": place,
            "close": close,
            "before": before,
            "after": after,
        }, indent=2))


if __name__ == "__main__":
    main()
