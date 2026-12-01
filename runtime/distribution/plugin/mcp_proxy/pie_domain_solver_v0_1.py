"""Receiver-local domain solver: legacy parent, not the protected system seed.

Working mutations remain session-local. Save replay artifacts through PIE before
ending a session; this launcher never silently promotes them into the bootstrap.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

from pie_mcp_proxy_v0_1 import _plugin_root, _plugin_solver_runtime


def domain_environment() -> dict[str, str]:
    runtime = _plugin_solver_runtime()
    generated = _plugin_root() / "runtime/tools/mcp-solver-v3/pie_bridge/generated"
    bootstrap = generated / "pie_v1_z3_items_v0_2.json"
    items = json.loads(bootstrap.read_text(encoding="utf-8"))
    if not isinstance(items, list) or len(items) != 50:
        raise ValueError("Expected the explicit 50-item domain parent")
    # Inherited monitor channels contain sender paths. Do not silently alias
    # them. Receiver channels must be supplied explicitly after binding.
    env = {**os.environ, "PYTHONPATH": runtime["src"],
           "MCP_SOLVER_BOOTSTRAP_ITEMS": str(bootstrap),
           "MCP_SOLVER_PROTECT_BOOTSTRAP": "1",
           "PIE_MONITOR_PROJECTION": str(generated / "pie_v1_z3_projection.json")}
    env.pop("PIE_MONITOR_REGISTRY", None)
    local = json.loads((_plugin_root() / "runtime.local.json").read_text(encoding="utf-8"))
    if local.get("domain_monitor_registry"):
        env["PIE_MONITOR_REGISTRY"] = str(Path(local["domain_monitor_registry"]).resolve())
    return env


def main() -> int:
    runtime = _plugin_solver_runtime()
    code = "from mcp_solver.core.__main__ import main_z3; raise SystemExit(main_z3())"
    child = subprocess.Popen([runtime["python"], "-c", code], env=domain_environment(),
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=sys.stderr,
                             text=True, encoding="utf-8",
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        for line in sys.stdin:
            message = json.loads(line)
            child.stdin.write(json.dumps(message) + "\n")
            child.stdin.flush()
            if "id" in message:
                while True:
                    reply = child.stdout.readline()
                    if not reply:
                        raise RuntimeError("Domain MCP child closed before replying")
                    print(reply.rstrip(), flush=True)
                    if "id" in json.loads(reply):
                        break
        return 0
    finally:
        child.stdin.close()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait(timeout=10)


if __name__ == "__main__":
    raise SystemExit(main())
