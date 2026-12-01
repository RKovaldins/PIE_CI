"""Startup transport for the plugin-owned ZP, using the existing Z3 server.

The source-derived protected projection is recovered on each fresh process.
It does not load the mutable domain bootstrap or replay domain hypotheses.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys

WORKSPACE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WORKSPACE / "Fin"))
from pie_runtime.forcing_map import protected_projection_source


def seed_source() -> str:
    root = WORKSPACE.parent
    anchors = [root / "core/TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE.txt",
               root / "operators/pie_main_operator_v1_14.py"]
    header = "# Owner: PIEplugin.BRAIN; supported protected projection, not all core laws\n"
    for path in anchors:
        header += f"# source: {path.as_posix()} sha256={hashlib.sha256(path.read_bytes()).hexdigest()}\n"
    return header + protected_projection_source()


def main() -> None:
    config = json.loads((WORKSPACE / "Fin/codex_plugin_pie_host_v0_1/.mcp.json").read_text())
    # The executable is an explicit configuration dependency, not a new solver.
    executable = config["mcpServers"]["pie-plugin-solver"]["env"]["PIE_SYSTEM_Z3_EXECUTABLE"]
    child = subprocess.Popen([executable], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=sys.stderr, text=True, encoding="utf-8", creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    seeded = False
    def send(message):
        child.stdin.write(json.dumps(message)+"\n"); child.stdin.flush()
    def response():
        while True:
            line = child.stdout.readline()
            if not line:
                raise RuntimeError("Z3 child closed before replying")
            value = json.loads(line)
            if "id" in value:
                return value
            print(line.rstrip(), flush=True)
    try:
        for line in sys.stdin:
            message = json.loads(line)
            if message.get("method") == "tools/call" and not seeded:
                send({"jsonrpc":"2.0","id":"pie-zp-startup","method":"tools/call",
                      "params":{"name":"add_item","arguments":{"index":0,"content":seed_source()}}})
                reply = response()
                if reply.get("error") or reply.get("result",{}).get("isError"):
                    raise RuntimeError("protected projection startup failed: "+json.dumps(reply))
                seeded = True
            send(message)
            if "id" in message:
                print(json.dumps(response()), flush=True)
    finally:
        child.stdin.close()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.terminate()


if __name__ == "__main__":
    main()
