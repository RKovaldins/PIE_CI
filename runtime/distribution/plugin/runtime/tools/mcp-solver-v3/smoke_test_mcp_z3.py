from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


SERVER = Path(__file__).parent / ".venv" / "Scripts" / "mcp-solver-z3.exe"
BOOTSTRAP = (
    Path(__file__).parent
    / "pie_bridge"
    / "generated"
    / "pie_v1_z3_items.json"
)


def text_payload(result: object) -> list[dict[str, object]]:
    content = getattr(result, "content", [])
    payloads: list[dict[str, object]] = []
    for item in content:
        text = getattr(item, "text", None)
        if text is None:
            continue
        try:
            payloads.append(json.loads(text))
        except json.JSONDecodeError:
            payloads.append({"text": text})
    return payloads


def content_summary(result: object) -> dict[str, object]:
    texts = [getattr(item, "text", "") for item in getattr(result, "content", [])]
    combined = "\n".join(texts)
    return {
        "characters": len(combined),
        "preview": combined[:500],
    }


async def main() -> None:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["MCP_SOLVER_BOOTSTRAP_ITEMS"] = str(BOOTSTRAP)
    params = StdioServerParameters(command=str(SERVER), args=[], env=env)

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            tool_names = [tool.name for tool in tools.tools]

            imported = await session.call_tool("get_model", {})
            imported_solve = await session.call_tool("solve_model", {"timeout": 20})

            await session.call_tool("clear_model", {})
            model = "\n".join(
                [
                    "x = Int('x')",
                    "solver = Solver()",
                    "solver.add(x >= 1, x <= 1)",
                    "variables = {'x': x}",
                    "if solver.check() == sat:",
                    "    export_solution(solver=solver, variables=variables)",
                    "else:",
                    "    export_solution(satisfiable=False, variables=variables)",
                ]
            )
            added = await session.call_tool("add_item", {"index": 0, "content": model})
            solved = await session.call_tool("solve_model", {"timeout": 20})

            await session.call_tool("clear_model", {})
            await session.call_tool(
                "add_item",
                {"index": 0, "content": "while True:\n    pass"},
            )
            bounded = await session.call_tool("solve_model", {"timeout": 1})

            print(json.dumps({
                "server": str(SERVER),
                "tools": tool_names,
                "imported_model": content_summary(imported),
                "imported_solve": text_payload(imported_solve),
                "add_item": text_payload(added),
                "solve_model": text_payload(solved),
                "timeout_boundary": text_payload(bounded),
            }, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
