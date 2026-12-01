#!/usr/bin/env python3
"""
Seed task: prepares an example invariant pack and invokes the world runner.

Behavior:
- Writes the example invariant pack into the conventional example location:
  CABBAGE UNIVERSE/examples/exact_transport_ring/invariant_pack.json
- Invokes CABBAGE UNIVERSE/run_vertical_slice.py as a subprocess
- Writes a small receipt to the orchestrator log folder (caller controls log path)

NOTE: This is a conservative wrapper; it does NOT modify existing runs/ folders.
"""
from __future__ import annotations
import json
import shutil
import subprocess
import sys
from pathlib import Path
import time

EXAMPLE_SRC = Path(__file__).resolve().parent.parent / "examples" / "invariant_pack_example.json"
TARGET_PATH = Path("CABBAGE UNIVERSE") / "examples" / "exact_transport_ring" / "invariant_pack.json"

def install_example():
    TARGET_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(EXAMPLE_SRC, TARGET_PATH)
    return TARGET_PATH

def run_world_runner(timeout=None):
    script = Path("CABBAGE UNIVERSE") / "run_vertical_slice.py"
    cmd = ["python", str(script)]
    start = time.time()
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
    duration = time.time() - start
    return {
        "cmd": cmd,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "duration_sec": duration,
    }

def main(argv=None):
    # Conservative flow: install example, then call runner
    print("Installing example invariant pack to", TARGET_PATH)
    install_example()
    print("Invoking world runner")
    res = run_world_runner()
    # Print minimal summary for orchestrator to store as a receipt
    print("returncode:", res["returncode"], "duration_sec:", res["duration_sec"])
    if res["returncode"] != 0:
        print("Error; runner stderr:", res["stderr"], file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main() or 0)
