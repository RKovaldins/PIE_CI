from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ROOT = Path(__file__).parents[1]
SERVER = ROOT / ".venv" / "Scripts" / "mcp-solver-z3.exe"
BOOTSTRAP = Path(__file__).parent / "generated" / "pie_v1_z3_items.json"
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
            tools = await session.list_tools()
            tool_names = [tool.name for tool in tools.tools]
            before = result_text(await session.call_tool("get_model", {}))
            solved = result_text(
                await session.call_tool("solve_model", {"timeout": 20})
            )
            monitor = json.loads(
                result_text(await session.call_tool("get_monitoring_snapshot", {}))
            )
            reset = result_text(await session.call_tool("clear_model", {}))
            after = result_text(await session.call_tool("get_model", {}))
            history = json.loads(
                result_text(
                    await session.call_tool("get_monitoring_history", {"limit": 10})
                )
            )
            print(
                json.dumps(
                    {
                        "model_items_before": len(before.splitlines()),
                        "solve_has_solution": "'status': 'success'" in solved,
                        "solve_has_extraction_errors": "Error extracting" in solved,
                        "reset_message": reset,
                        "model_items_after_reset": len(after.splitlines()),
                        "bootstrap_preserved": before == after,
                        "monitor_tools_present": {
                            "get_monitoring_snapshot",
                            "get_monitoring_history",
                        }.issubset(tool_names),
                        "monitor_solved_current_revision": monitor["live_model"][
                            "solved_current_revision"
                        ],
                        "monitor_inherited_channel_count": len(
                            monitor["inherited_channels"]
                        ),
                        "monitor_feedback_is_automatic": monitor["boundary"][
                            "feeds_constraints_automatically"
                        ],
                        "monitor_history_events": [
                            row["event"] for row in history["events"]
                        ],
                    },
                    indent=2,
                )
            )


if __name__ == "__main__":
    asyncio.run(main())
