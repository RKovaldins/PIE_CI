"""Read-only service probe; write one deployment witness without invoking Qwen."""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
from pathlib import Path
import urllib.request

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def read_status(port: int) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=8) as response:
        return json.load(response)


async def probe(bundle: Path, output: Path) -> dict:
    local = json.loads((bundle / "runtime.local.json").read_text(encoding="utf-8"))
    config = json.loads((bundle / ".mcp.json").read_text(encoding="utf-8"))
    server = config["mcpServers"]["pie-host-runtime"]
    environment = {**os.environ, **server["env"], "PYTHONDONTWRITEBYTECODE": "1"}
    statuses = {str(port): read_status(port) for port in (27631, 27632)}
    codex_root = (Path(local["data_root"]) / "backend").resolve()
    assert statuses["27632"]["state"] == "READY"
    assert statuses["27631"]["state"] == "READY"
    assert Path(statuses["27632"]["path_bindings"]["run_root"]).resolve() == codex_root
    assert Path(statuses["27631"]["path_bindings"]["run_root"]).resolve() != codex_root
    assert statuses["27632"]["pid"] != statuses["27631"]["pid"]
    assert statuses["27632"]["path_bindings"]["runtime_root"] == statuses["27631"]["path_bindings"]["runtime_root"]
    params = StdioServerParameters(command=server["command"], args=server["args"],
                                  cwd=str(bundle), env=environment)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            response = await session.call_tool("pie_status", {})
            assert not response.isError
            payload = json.loads(next(block.text for block in response.content if block.type == "text"))
            assert payload["backend_url"] == "http://127.0.0.1:27632"
            assert payload["pid"] == statuses["27632"]["pid"]
    old_env = os.environ.copy()
    try:
        os.environ.update(environment)
        # Exercise command-hook resolution with no MCP endpoint overrides.
        os.environ.pop("PIE_ASSISTANT_HOST", None)
        os.environ.pop("PIE_ASSISTANT_PORT", None)
        hook_path = bundle / "hooks/pie_session_start_v0_1.py"
        spec = importlib.util.spec_from_file_location("dual_host_session_probe", hook_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        command = module._backend_command(bundle, Path(local["data_root"]))
        assert command[command.index("--port") + 1] == "27632"
        pre_path = bundle / "hooks/pie_pre_tool_use_v0_1.py"
        spec = importlib.util.spec_from_file_location("dual_host_boundary_probe", pre_path)
        pre = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pre)
        active = pre._active_cell()
        with urllib.request.urlopen("http://127.0.0.1:27632/active", timeout=8) as response:
            assert active == json.load(response)
    finally:
        os.environ.clear()
        os.environ.update(old_env)
    result = {
        "schema": "pie-dual-host-deployment-witness-v0.1", "verdict": "PASS",
        "checks": ["both backends READY", "distinct backend PIDs and run roots",
                   "same installed runtime root", "fresh Codex MCP gateway reaches 27632",
                   "SessionStart resolves 27632 from local binding",
                   "PreToolUse reads Codex's active cell"],
        "services": {port: {"pid": status["pid"], "path_bindings": status["path_bindings"]}
                     for port, status in statuses.items()},
        "codex_xi_root": environment["PIE_HOST_XI_ROOT"],
        "qwen_generation_invoked": False, "certifies": "deployment connectivity only",
        "existing_chat_proxy_requires_reload": True,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(probe(args.bundle_root.resolve(), args.output.resolve())), indent=2))


if __name__ == "__main__":
    main()
