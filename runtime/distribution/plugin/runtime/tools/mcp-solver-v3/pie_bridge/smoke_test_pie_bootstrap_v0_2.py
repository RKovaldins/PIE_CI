from __future__ import annotations

import asyncio
import ast
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ROOT = Path(__file__).parents[1]
SERVER = ROOT / ".venv" / "Scripts" / "mcp-solver-z3.exe"
BOOTSTRAP = Path(__file__).parent / "generated" / "pie_v1_z3_items_v0_2.json"
PROJECTION = Path(__file__).parent / "generated" / "pie_v1_z3_projection.json"
MONITOR_REGISTRY = Path(__file__).parent / "generated" / "pie_monitor_registry.json"


def result_text(result: object) -> str:
    return "\n".join(
        getattr(item, "text", "") for item in getattr(result, "content", [])
    )


async def main() -> None:
    env = os.environ.copy()
    env.update(
        {
            "PYTHONUTF8": "1",
            "MCP_SOLVER_BOOTSTRAP_ITEMS": str(BOOTSTRAP),
            "MCP_SOLVER_PROTECT_BOOTSTRAP": "1",
            "PIE_MONITOR_PROJECTION": str(PROJECTION),
            "PIE_MONITOR_REGISTRY": str(MONITOR_REGISTRY),
        }
    )
    params = StdioServerParameters(command=str(SERVER), args=[], env=env)

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            solved = ast.literal_eval(
                result_text(await session.call_tool("solve_model", {"timeout": 20}))
            )
            values = solved["values"]
            before = result_text(await session.call_tool("get_model", {}))
            await session.call_tool("clear_model", {})
            after = result_text(await session.call_tool("get_model", {}))
            result = {
                "satisfiable": solved["satisfiable"],
                "witness_count": values["Witness_count"],
                "internal_close": values["Internal_close"],
                "readable_close": values["Readable_close"],
                "readout_residue": values["readout_residue"],
                "item_count": len(before.splitlines()),
                "protected_reset_restores_v0_2": before == after,
            }
            expected = {
                "satisfiable": True,
                "witness_count": 10,
                "internal_close": True,
                "readable_close": False,
                "readout_residue": True,
                "item_count": 50,
                "protected_reset_restores_v0_2": True,
            }
            if result != expected:
                raise AssertionError(
                    json.dumps({"expected": expected, "actual": result}, indent=2)
                )
            print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
