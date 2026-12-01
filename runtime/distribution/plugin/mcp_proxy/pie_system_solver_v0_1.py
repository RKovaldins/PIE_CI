"""Startup transport for the plugin-owned ZP, using the existing Z3 server.

The source-derived protected projection is recovered on each fresh process.
It does not load the mutable domain bootstrap or replay domain hypotheses.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from pie_mcp_proxy_v0_1 import _bundled_workspace, _plugin_solver_runtime

WORKSPACE = _bundled_workspace()
sys.path.insert(0, str(WORKSPACE / "Fin"))
from pie_runtime.forcing_map import protected_projection_source


def seed_source() -> str:
    root = WORKSPACE.parent
    anchors = [root / "core/TYPED_OPERATOR_RING_v0_35_EPOCH_13_REFLEXIVE_PILE_PLAN_DEVELOPMENT_CANDIDATE.txt",
               root / "operators/pie_main_operator_v1_14.py"]
    header = "# Owner: PIEplugin.BRAIN; supported protected projection, not all core laws\n"
    for path in anchors:
        header += f"# source: {path.as_posix()} sha256={hashlib.sha256(path.read_bytes()).hexdigest()}\n"
    return (header + "from z3 import Solver, sat\nsolver = Solver()\n"
            + protected_projection_source()
            + "variables = {'candidate_is_meta': candidate_is_meta, "
              "'candidate_route': candidate_route, "
              "'candidate_is_description': candidate_is_description, "
              "'candidate_has_actual_return': candidate_has_actual_return, "
              "'candidate_enacts_change': candidate_enacts_change}\n"
              "if solver.check() == sat:\n"
              "    export_solution(solver=solver, variables=variables)\n"
              "else:\n"
              "    export_solution(satisfiable=False, variables=variables)\n")


def main() -> None:
    runtime = _plugin_solver_runtime()
    command = [runtime["python"], "-c", "import sys; sys.path.insert(0, "
               + repr(runtime["src"]) + "); from mcp_solver.core.__main__ import main_z3; raise SystemExit(main_z3())"]
    child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=sys.stderr, text=True, encoding="utf-8", env={**os.environ, "PYTHONPATH":runtime["src"]},
        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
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
                result = reply.get("result", {})
                if (reply.get("error") or result.get("isError")
                        or any(block.get("text", "").startswith("Failed to")
                               for block in result.get("content", []))):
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
